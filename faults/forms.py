from django import forms

from devices.models import Device

from .models import Fault


class FaultForm(forms.ModelForm):
    description = forms.CharField(widget=forms.Textarea, max_length=2000, label="Açıklama")

    class Meta:
        model = Fault
        fields = ["device", "title", "description", "priority"]
        labels = {
            "device": "Cihaz",
            "title": "Başlık",
            "priority": "Öncelik",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["device"].queryset = Device.objects.exclude(status=Device.Status.RETIRED)
