from import_export import resources
from import_export.fields import Field
from import_export.widgets import ForeignKeyWidget, DateWidget, Widget
from .models import Device, Customer, Model, DeviceConfiguration, Type, Inventory, Location


class CustomerByExportLabelWidget(Widget):
    """
    Import/Export for Customer on the same text as Customer.__str__:
    `last_name, first_name` (e.g. \"BNB, Siraj\").
    ForeignKeyWidget(field='last_name') looked for last_name == the whole
    string and raised DoesNotExist.
    """

    def clean(self, value, row=None, **kwargs):
        val = super().clean(value)
        if val in (None, ""):
            return None
        s = str(val).strip()
        if not s:
            return None
        if s.isdigit():
            return Customer.objects.get(pk=int(s))
        if "," in s:
            last, first = s.split(",", 1)
            last, first = last.strip(), first.strip()
            if first:
                return Customer.objects.get(
                    last_name__iexact=last, first_name__iexact=first
                )
            return Customer.objects.get(last_name__iexact=last)
        return Customer.objects.get(last_name__iexact=s)

    def render(self, value, obj=None, **kwargs):
        if value is None:
            return ""
        return str(value) if self.coerce_to_string else value


class DeviceConfigurationByStrWidget(Widget):
    """
    Import/export device configuration using the same joined string shown in selects.
    Imports may also use the numeric primary key.
    """

    def clean(self, value, row=None, **kwargs):
        val = super().clean(value)
        if val in (None, ""):
            return None
        s = str(val).strip()
        if not s:
            return None
        if s.isdigit():
            try:
                return DeviceConfiguration.objects.get(pk=int(s))
            except DeviceConfiguration.DoesNotExist as e:
                raise ValueError(f"No configuration with id={s}") from e
        for cfg in DeviceConfiguration.objects.iterator():
            if str(cfg) == s:
                return cfg
        raise ValueError(f"No configuration matching: {s!r}")

    def render(self, value, obj=None, **kwargs):
        if value is None:
            return ""
        return str(value) if self.coerce_to_string else value


# Field names and labels for the device list export UI (must match DevicelistResource).
DEVICE_EXPORT_FIELD_DEFS = (
    ("hostname", "Hostname"),
    ("customer", "Customer"),
    ("model", "Model"),
    ("configuration", "Configuration"),
    ("serialn", "S/N"),
    ("tag", "Asset tag"),
    ("type", "Type"),
    ("location", "Location"),
    ("status", "Status"),
    ("substatus", "Substatus"),
    ("warranty", "Warranty"),
    ("software", "Software"),
)

ALLOWED_DEVICE_EXPORT_FIELDS = frozenset(name for name, _ in DEVICE_EXPORT_FIELD_DEFS)


class ChoiceLabelWidget(Widget):
    """Maps model choice codes to labels in Excel; import accepts label or code."""

    def __init__(self, choices, **kwargs):
        self._by_code = {c: l for c, l in choices}
        self._by_label = {l.lower(): c for c, l in choices}
        super().__init__(**kwargs)

    def clean(self, value, row=None, **kwargs):
        if value in (None, ''):
            return value
        s = str(value).strip()
        if s in self._by_code:
            return s
        return self._by_label.get(s.lower(), s)

    def render(self, value, obj=None, **kwargs):
        if value in (None, ''):
            return ''
        return self._by_code.get(value, str(value)) if self.coerce_to_string else value


class DevicelistResource(resources.ModelResource):
    """
        Import Device
    """

    hostname = Field(attribute='hostname', column_name='Hostname')
    customer = Field(
        attribute="customer",
        column_name="Customer",
        widget=CustomerByExportLabelWidget(),
    )
    model = Field(attribute='model', column_name='Model', widget=ForeignKeyWidget(Model, 'name'))
    configuration = Field(
        attribute='configuration',
        column_name='Configuration',
        widget=DeviceConfigurationByStrWidget(),
    )
    serialn = Field(attribute='serialn', column_name='S/N')
    tag = Field(attribute='tag', column_name='Tag')
    type = Field(column_name='Type', attribute='type', widget=ForeignKeyWidget(Type, 'type'))
    location = Field(attribute='location', column_name='Location', widget=ForeignKeyWidget(Location, 'name'))
    status = Field(
        attribute='status',
        column_name='Status',
        widget=ChoiceLabelWidget(Device.LOAN_STATUS),
    )
    substatus = Field(
        attribute='substatus',
        column_name='SubStatus',
        widget=ChoiceLabelWidget(Device.LOAN_SUBSTATUS),
    )
    warranty = Field(attribute='warranty', column_name='Warranty', widget=DateWidget('%d/%m/%Y'))
    software = Field(attribute='software', column_name='Software')

    class Meta:
        model = Device
        # Limit to the columns we expose in the app export/import; avoids extra model
        # fields (created, modified, notes) on exports and import templates.
        fields = (
            "hostname",
            "customer",
            "model",
            "configuration",
            "serialn",
            "tag",
            "type",
            "location",
            "status",
            "substatus",
            "warranty",
            "software",
        )
        import_id_fields = (
            'hostname',
            'customer',
            'model',
            'configuration',
            'serialn',
            'tag',
            'type',
            'location',
            'status',
            'substatus',
            'warranty',
            'software',
        )

class AssettagResource(resources.ModelResource):
    """
       Import Asset tag and Serial Number
    """

    num = Field(attribute='num', column_name='AssetTag')
    snum = Field(attribute='snum', column_name='SN')

    class Meta:
        model = Inventory
        exclude = ('id', )
        import_id_fields = ('num', 'snum', )
