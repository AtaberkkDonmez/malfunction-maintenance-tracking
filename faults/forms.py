from django import forms
from django.contrib.auth import get_user_model

from devices.models import Device

from .models import Fault

User = get_user_model()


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


class AssignForm(forms.Form):
    assignee = forms.ModelChoiceField(
        queryset=User.objects.filter(role=User.Role.TECHNICIAN, is_active=True).order_by("username"),
        label="Teknisyen",
    )


class CloseForm(forms.Form):
    note = forms.CharField(widget=forms.Textarea, label="Çözüm notu")


class ReopenForm(forms.Form):
    reason = forms.CharField(widget=forms.Textarea, label="Gerekçe")


class NoteForm(forms.Form):
    note = forms.CharField(widget=forms.Textarea, label="Not")
