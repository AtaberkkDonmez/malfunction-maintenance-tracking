from django import forms

from .models import Device


class DeviceForm(forms.ModelForm):
    class Meta:
        model = Device
        fields = ["code", "name", "category", "location", "serial_number", "status"]
        labels = {
            "code": "Envanter kodu",
            "name": "Ad",
            "category": "Kategori",
            "location": "Konum",
            "serial_number": "Seri numarası",
            "status": "Durum",
        }
        error_messages = {
            "code": {"unique": "Bu envanter kodu zaten kullanılıyor."},
        }

    def clean_code(self):
        return self.cleaned_data["code"].upper()
