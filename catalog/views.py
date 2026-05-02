from urllib.parse import urlencode

from django.conf import settings
from django.core import signing
from django.http import Http404, HttpResponse
from django.utils import timezone
import tablib
from tablib.exceptions import UnsupportedFormat
from import_export.results import RowResult
from .resources import (
    DevicelistResource,
    DEVICE_EXPORT_FIELD_DEFS,
    ALLOWED_DEVICE_EXPORT_FIELDS,
)
from django.shortcuts import render, get_object_or_404, redirect

# Excel / CSV for device export, import, and import templates (tablib + MIME)
DEVICE_SPREADSHEET_FORMATS = {
    "xlsx": {
        "content_type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "tablib": "xlsx",
        "import_suffix": ".xlsx",
    },
    "csv": {
        "content_type": "text/csv; charset=utf-8",
        "tablib": "csv",
        "import_suffix": ".csv",
    },
}
from django.core.paginator import Paginator
from django.views import View
from django.views.generic import ListView
from django.db.models import Count, Q
from django.contrib import messages
from .models import Device, Customer, Model, Tracker, Inventory, Department, Type
from .forms import DeviceQuickAddForm
from django.views import generic
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie


DEVICE_PUBLIC_SCAN_SALT = 'catalog.device-public-scan-v1'


def _customer_location_map():
    """Map customer primary key (string) → that customer's Location id, for device forms."""
    return {
        str(pk): lid
        for pk, lid in Customer.objects.order_by().values_list('pk', 'location_id')
    }

def build_public_device_scan_url(request, device_pk):
    """Absolute URL for QR codes; uses PUBLIC_SCAN_BASE_URL when set (production domain)."""
    token = signing.dumps(str(device_pk), salt=DEVICE_PUBLIC_SCAN_SALT)
    path = reverse('catalog:device-public-scan') + '?' + urlencode({'t': token})
    base = getattr(settings, 'PUBLIC_SCAN_BASE_URL', '') or ''
    base = base.rstrip('/')
    if base:
        return base + path
    return request.build_absolute_uri(path)


# Create your views here.
@login_required
def index(request):
    """
    Index page with count stock
    """
    # Type is a ForeignKey to Type; match labels on Type.type (case-insensitive).
    num_devices = Device.objects.count()
    num_lt = Device.objects.filter(
        Q(type__type__icontains='laptop') | Q(type__type__icontains='notebook')
    ).count()
    num_dt = Device.objects.filter(
        Q(type__type__icontains='desktop')
        | Q(type__type__icontains='all-in-one')
        | Q(type__type__icontains='all in one')
    ).count()
    num_mt = Device.objects.filter(type__type__icontains='monitor').count()
    # Status codes: '0' Received, '1' Deployed, '3' In Stock (see Device.LOAN_STATUS)
    num_dl_dep = Device.objects.filter(status='1').count()
    num_dv_stk = Device.objects.filter(status='3').count()
    num_dv_new = Device.objects.filter(status='0').count()

    num_authors = Customer.objects.count()
    num_visits = request.session.get('num_visits', 0)
    request.session['num_visits'] = num_visits + 1

    return render(
        request,
        'index1.html',
        context={
            'num_devices': num_devices,
            'num_lt': num_lt,
            'num_dt': num_dt,
            'num_mt': num_mt,
            'num_dl_dep': num_dl_dep,
            'num_dv_stk': num_dv_stk,
            'num_dv_new': num_dv_new,
            'num_authors': num_authors,
            'num_visits': num_visits,
        },
    )

""" Device List view """
@method_decorator(ensure_csrf_cookie, name="dispatch")
class DeviceListView(LoginRequiredMixin, generic.ListView):
    model = Device
    context_object_name = 'device_list'   # ваше собственное имя переменной контекста в шаблоне
    list_display = ('title', 'display_model', 'customer', 'display_status', 'serialn', 'substatus', 'tag')
    queryset = Device.objects.all()
    template_name = 'catalog/device_list.html'

    def get_queryset(self):
        return Device.objects.select_related(
            'customer',
            'model',
            'configuration',
        ).all()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if 'add_form' not in context:
            context['add_form'] = DeviceQuickAddForm()
        context['device_export_field_defs'] = DEVICE_EXPORT_FIELD_DEFS
        context['customer_location_map'] = _customer_location_map()
        return context

    def post(self, request, *args, **kwargs):
        form = DeviceQuickAddForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Asset saved successfully.')
            return redirect('catalog:devices')
        self.object_list = self.get_queryset()
        context = self.get_context_data()
        context['add_form'] = form
        return self.render_to_response(context)


class DeviceExportView(LoginRequiredMixin, View):
    """
    Download devices in tabular format.
    GET: all columns, Excel (backward compatible with old links).
    POST: `export_format` and `export_fields` from the device list export modal.
    """

    def get(self, request, *args, **kwargs):
        return self._export_response(request, export_fields=None, file_format="xlsx")

    def post(self, request, *args, **kwargs):
        file_format = (request.POST.get("export_format") or "xlsx").lower().strip()
        if file_format not in DEVICE_SPREADSHEET_FORMATS:
            file_format = "xlsx"
        names = [
            n
            for n in request.POST.getlist("export_fields")
            if n in ALLOWED_DEVICE_EXPORT_FIELDS
        ]
        if not names:
            messages.error(request, "Select at least one column to export.")
            return redirect("catalog:devices")
        return self._export_response(
            request, export_fields=names, file_format=file_format
        )

    def _export_response(self, request, export_fields, file_format):
        resource = DevicelistResource()
        if export_fields is not None:
            dataset = resource.export(export_fields=export_fields)
        else:
            dataset = resource.export()
        cfg = DEVICE_SPREADSHEET_FORMATS[file_format]
        tab_name = cfg["tablib"]
        try:
            payload = dataset.export(tab_name)
        except UnsupportedFormat:
            messages.error(
                request,
                "That export is not available on this server. For Excel, run: pip install openpyxl",
            )
            return redirect("catalog:devices")
        if file_format == "csv" and isinstance(payload, str):
            payload = "\ufeff" + payload
        response = HttpResponse(
            payload,
            content_type=cfg["content_type"],
        )
        n = timezone.now()
        if settings.USE_TZ and timezone.is_aware(n):
            n = timezone.localtime(n)
        stamp = n.strftime("%Y%m%d_%H%M")
        base = f"devices_{stamp}"
        response["Content-Disposition"] = f'attachment; filename="{base}.{file_format}"'
        return response


class DeviceImportTemplateView(LoginRequiredMixin, View):
    """Empty file with the same column headers as device import (for filling in and re-uploading)."""

    def get(self, request, *args, **kwargs):
        file_format = (request.GET.get("format") or "xlsx").lower().strip()
        if file_format not in DEVICE_SPREADSHEET_FORMATS:
            file_format = "xlsx"
        resource = DevicelistResource()
        order = [name for name, _ in DEVICE_EXPORT_FIELD_DEFS]
        headers = resource.get_export_headers(selected_fields=order)
        data = tablib.Dataset(headers=headers)
        cfg = DEVICE_SPREADSHEET_FORMATS[file_format]
        try:
            payload = data.export(cfg["tablib"])
        except UnsupportedFormat:
            messages.error(
                request,
                "That file type is not available. For Excel, run: pip install openpyxl",
            )
            return redirect("catalog:devices")
        if file_format == "csv" and isinstance(payload, str):
            payload = "\ufeff" + payload
        n = timezone.now()
        if settings.USE_TZ and timezone.is_aware(n):
            n = timezone.localtime(n)
        stamp = n.strftime("%Y%m%d_%H%M")
        base = f"device_import_template_{stamp}"
        response = HttpResponse(
            payload,
            content_type=cfg["content_type"],
        )
        response["Content-Disposition"] = f'attachment; filename="{base}.{file_format}"'
        return response


class DeviceImportView(LoginRequiredMixin, View):
    http_method_names = ["post"]

    def post(self, request, *args, **kwargs):
        file_format = (request.POST.get("import_format") or "xlsx").lower().strip()
        if file_format not in DEVICE_SPREADSHEET_FORMATS:
            file_format = "xlsx"
        expected = DEVICE_SPREADSHEET_FORMATS[file_format]["import_suffix"]
        upload = request.FILES.get("file")
        if not upload:
            messages.error(request, "Please select a file to import.")
            return redirect("catalog:devices")
        name = (upload.name or "").lower()
        if not name.endswith(expected):
            messages.error(
                request,
                f"Upload a {file_format.upper()} file (must end with {expected}, matching the template you used).",
            )
            return redirect("catalog:devices")
        raw = upload.read()
        try:
            dataset = self._load_dataset(raw, file_format)
        except Exception as exc:
            messages.error(request, f"Could not read the file: {exc}")
            return redirect("catalog:devices")
        if not len(dataset):
            messages.warning(
                request,
                "The file has no data rows to import. Add at least one row under the header.",
            )
            return redirect("catalog:devices")
        resource = DevicelistResource()
        result = resource.import_data(
            dataset, dry_run=False, raise_errors=False, user=request.user
        )
        if result.has_errors() or result.has_validation_errors():
            err_parts = [str(e) for e in result.base_errors]
            for row_no, err_list in result.row_errors():
                err_parts.append(f"row {row_no}: {err_list!r}")
            if result.invalid_rows:
                err_parts.append(f"{len(result.invalid_rows)} row(s) failed validation.")
            msg = " — ".join(err_parts)[:2000]
            messages.error(request, f"Import could not complete cleanly. {msg}")
        else:
            new = result.totals[RowResult.IMPORT_TYPE_NEW]
            upd = result.totals[RowResult.IMPORT_TYPE_UPDATE]
            messages.success(
                request,
                f"Import finished: {new} new, {upd} updated.",
            )
        return redirect("catalog:devices")

    @staticmethod
    def _load_dataset(raw, file_format):
        if file_format == "csv":
            try:
                text = raw.decode("utf-8-sig")
            except UnicodeDecodeError:
                text = raw.decode("latin-1")
            dataset = tablib.Dataset()
            dataset.load(text, format="csv")
            return dataset
        dataset = tablib.Dataset()
        dataset.load(raw, format="xlsx")
        return dataset


class DeviceUpdateView(LoginRequiredMixin, generic.UpdateView):
    model = Device
    form_class = DeviceQuickAddForm
    template_name = 'catalog/device_edit.html'
    context_object_name = 'device'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['customer_location_map'] = _customer_location_map()
        return context

    def get_success_url(self):
        return reverse('catalog:devices')

    def form_valid(self, form):
        messages.success(self.request, 'Asset updated successfully.')
        return super().form_valid(form)


""" Compact device info for QR scan (mobile-friendly). """
class DeviceScanView(LoginRequiredMixin, generic.DetailView):
    model = Device
    context_object_name = 'device'
    template_name = 'catalog/device_scan.html'

    def get_queryset(self):
        return Device.objects.select_related('customer', 'model', 'configuration', 'location', 'type')


class DevicePublicScanView(View):
    """
    Public asset page for QR scans (no login).
    URL carries a signed token so IDs are not guessable.
    """

    def get(self, request):
        token = (request.GET.get('t') or '').strip()
        if not token:
            raise Http404('Missing link token.')
        try:
            pk = int(signing.loads(token, salt=DEVICE_PUBLIC_SCAN_SALT))
        except signing.BadSignature:
            raise Http404('Invalid or tampered link.')
        except (TypeError, ValueError):
            raise Http404('Invalid link.')
        device = get_object_or_404(
            Device.objects.select_related('customer', 'model', 'configuration', 'location', 'type'),
            pk=pk,
        )
        return render(request, 'catalog/device_scan_public.html', {'device': device})


""" Device detail view """
class DeviceDetailView(LoginRequiredMixin, generic.DetailView):
    model = Device

    def get_queryset(self):
        return Device.objects.select_related(
            'customer',
            'model',
            'configuration',
            'location',
            'type',
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        dev = self.object
        context['device_transfers'] = (
            Tracker.objects.filter(Q(equip=dev) | Q(equip1=dev))
            .select_related(
                'deptout',
                'deptin',
                'customer',
                'cus2',
                'equip',
                'equip1',
            )
            .order_by('-credate', '-id')
        )
        return context

    def device_detail_view(request, pk):
        try:
            device_id = Device.objects.get(pk=pk)
        except Device.DoesNotExist:
            raise Http404("Book does not exist")

        return render(
            request,
            'catalog/device_detail.html',
            context={'device': device_id, }
        )

""" Customer list view """
class CustomerListView(LoginRequiredMixin, generic.ListView):
    model = Customer
    context_object_name = 'customer_list'   # ваше собственное имя переменной контекста в шаблоне
    list_display = ('last_name', 'first_name', 'department', 'location')
    queryset = Customer.objects.all()
    template_name = 'catalog/customer_list.html'
    paginate_by = 30

    def get_queryset(self):
        return Customer.objects.all()

""" Customer detail view """
class CustomerDetailView(LoginRequiredMixin, generic.DetailView):
    model = Customer
    context_object_name = 'customer'

    template_name = 'catalog/customer_detail.html'

    def get_queryset(self):
        return Customer.objects.all()

    def get_context_data(self, **kwargs):
        cid = get_object_or_404(Customer, pk=self.kwargs['pk'])
        context = super().get_context_data(**kwargs)
        context['customer_detail'] = Device.objects.select_related(
            'model',
            'configuration',
        ).filter(customer_id=cid)
        return context


""" Tracker list view — transfer records; each row opens transfer detail. """
class TrackerListView(LoginRequiredMixin, generic.ListView):
    model = Tracker
    context_object_name = 'tracker_list'
    template_name = 'catalog/tracker_list.html'
    paginate_by = 30

    def get_queryset(self):
        return (
            Tracker.objects.select_related(
                'customer',
                'cus2',
                'deptout',
                'deptin',
                'equip',
                'equip__model',
                'equip1',
                'equip1__model',
            )
            .all()
        )


""" Tracker detail view """
class TrackerDetailView(LoginRequiredMixin, generic.DetailView):
    model = Tracker
    context_object_name = 'tracker'

    template_name = 'catalog/tracker_detail.html'
    def get_queryset(self):
        return Tracker.objects.all()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['tracker_listkz'] = Customer.objects.all()
        return context

""" Search view """
class SearchResultsView(LoginRequiredMixin, generic.ListView):
    model = Device
    template_name = 'search_result.html'
    context_object_name = 'object_list'


    def get_queryset(self):
        query = (self.request.GET.get('q') or '').strip()
        if not query:
            return Device.objects.none()
        return (
            Device.objects.select_related(
                "customer",
                "model",
                "configuration",
                "type",
            )
            .filter(
                Q(hostname__icontains=query)
                | Q(serialn__icontains=query)
                | Q(tag__icontains=query)
                | Q(notes__icontains=query)
                | Q(software__icontains=query)
                | Q(status__icontains=query)
                | Q(substatus__icontains=query)
                | Q(customer__first_name__icontains=query)
                | Q(customer__last_name__icontains=query)
                | Q(model__name__icontains=query)
                | Q(configuration__ram__icontains=query)
                | Q(configuration__storage__icontains=query)
                | Q(configuration__generation__icontains=query)
                | Q(configuration__cores__icontains=query)
                | Q(type__type__icontains=query)
                | Q(location__name__icontains=query)
            )
            .distinct()
        )

""" Inventory — filtered device list (GET query params). """
class InventoryListView(LoginRequiredMixin, generic.ListView):
    model = Device
    context_object_name = 'device_list'
    template_name = 'inv.html'
    paginate_by = 48

    def get_queryset(self):
        qs = Device.objects.select_related(
            'customer__department',
            'model',
            'configuration',
            'type',
            'location',
        ).all()
        g = self.request.GET
        status = (g.get('status') or '').strip()
        if status:
            qs = qs.filter(status=status)
        customer = (g.get('customer') or '').strip()
        if customer.isdigit():
            qs = qs.filter(customer_id=int(customer))
        department = (g.get('department') or '').strip()
        if department.isdigit():
            qs = qs.filter(customer__department_id=int(department))
        hw_model = (g.get('model') or '').strip()
        if hw_model.isdigit():
            qs = qs.filter(model_id=int(hw_model))
        device_type = (g.get('type') or '').strip()
        if device_type.isdigit():
            qs = qs.filter(type_id=int(device_type))
        return qs.order_by('-modified')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = {k: v for k, v in self.request.GET.items() if k != 'page' and v}
        context['filter_query'] = urlencode(params)
        g = self.request.GET
        context['filter_status'] = g.get('status', '')
        context['filter_customer'] = g.get('customer', '')
        context['filter_department'] = g.get('department', '')
        context['filter_model'] = g.get('model', '')
        context['filter_type'] = g.get('type', '')
        context['status_choices'] = Device.LOAN_STATUS
        context['customers'] = Customer.objects.order_by('last_name', 'first_name')
        context['departments'] = Department.objects.order_by('name')
        context['hw_models'] = Model.objects.order_by('name')
        context['device_types'] = Type.objects.order_by('type')
        context['inventory_rows'] = [
            {
                'device': d,
                'scan_url': build_public_device_scan_url(self.request, d.pk),
            }
            for d in context['device_list']
        ]
        context['public_scan_base_url'] = getattr(settings, 'PUBLIC_SCAN_BASE_URL', '') or ''
        return context


""" Print QR labels from Admin → Inventory rows. """
class InventoryLabelsListView(LoginRequiredMixin, generic.ListView):
    model = Inventory
    context_object_name = 'object_list'
    template_name = 'inv_labels.html'
    paginate_by = 48