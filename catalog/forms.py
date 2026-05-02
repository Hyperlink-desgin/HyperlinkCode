from django import forms

from .models import (
    Customer,
    Device,
    DeviceConfiguration,
    Location,
    Model as HwModel,
    Type,
)


class DeviceQuickAddForm(forms.ModelForm):
    """Modal form for creating a device from the device list page."""

    class Meta:
        model = Device
        fields = [
            "hostname",
            "model",
            "configuration",
            "type",
            "serialn",
            "tag",
            "customer",
            "location",
            "status",
            "substatus",
            "software",
            "notes",
        ]
        widgets = {
            "hostname": forms.TextInput(
                attrs={"class": "form-control", "autocomplete": "off", "maxlength": "20"}
            ),
            "serialn": forms.TextInput(attrs={"class": "form-control", "maxlength": "30"}),
            "tag": forms.TextInput(attrs={"class": "form-control", "maxlength": "10"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
            "software": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
            "model": forms.Select(attrs={"class": "form-control"}),
            "configuration": forms.Select(attrs={"class": "form-control"}),
            "type": forms.Select(attrs={"class": "form-control"}),
            "customer": forms.Select(attrs={"class": "form-control"}),
            "location": forms.Select(attrs={"class": "form-control"}),
            "status": forms.Select(attrs={"class": "form-control"}),
            "substatus": forms.Select(attrs={"class": "form-control"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["hostname"].required = True
        self.fields["model"].required = True
        self.fields["model"].empty_label = "Select hardware model…"
        self.fields["type"].required = False
        self.fields["type"].empty_label = "—"
        self.fields["customer"].required = False
        self.fields["customer"].empty_label = "—"
        self.fields["location"].required = False
        self.fields["location"].empty_label = "—"
        self.fields["configuration"].required = False
        self.fields["configuration"].empty_label = "—"
        self.fields["model"].queryset = HwModel.objects.order_by("name")
        self.fields["configuration"].queryset = DeviceConfiguration.objects.order_by(
            "ram", "storage", "generation", "cores"
        )
        self.fields["customer"].queryset = Customer.objects.order_by("last_name", "first_name")
        self.fields["type"].queryset = Type.objects.order_by("type")
        self.fields["location"].queryset = Location.objects.order_by("name")
