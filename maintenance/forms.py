from django import forms
from django.db.models import Q
from django.utils import timezone

from devices.models import Device

from .models import MaintenancePlan


class MaintenancePlanForm(forms.ModelForm):
    class Meta:
        model = MaintenancePlan
        fields = ["device", "title", "interval_days", "next_due_date", "is_active"]
        labels = {
            "device": "Cihaz",
            "title": "Başlık",
            "interval_days": "Bakım aralığı (gün)",
            "next_due_date": "Sonraki bakım tarihi",
            "is_active": "Aktif",
        }
        widgets = {"next_due_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        usable = ~Q(status=Device.Status.RETIRED)
        if self.instance.pk:
            usable |= Q(pk=self.instance.device_id)
        self.fields["device"].queryset = Device.objects.filter(usable)
        if self.instance.pk:
            # Tarih, sayfanın açıldığı andaki değerle karşılaştırılır (bkz. plan_update).
            self.fields["next_due_date"].show_hidden_initial = True


class CompleteMaintenanceForm(forms.Form):
    performed_on = forms.DateField(
        label="Bakım tarihi",
        initial=timezone.localdate,
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )
    note = forms.CharField(widget=forms.Textarea, label="Not", required=False, max_length=2000)
