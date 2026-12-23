from django import forms
from django.contrib.auth.forms import AuthenticationForm


class LoginForm(AuthenticationForm):
    username = forms.CharField(label="Kullanıcı adı", widget=forms.TextInput(attrs={"autofocus": True}))
    password = forms.CharField(label="Parola", strip=False, widget=forms.PasswordInput)

    error_messages = {
        "invalid_login": "Kullanıcı adı veya parola hatalı.",
        "inactive": "Bu hesap devre dışı bırakılmış.",
    }
