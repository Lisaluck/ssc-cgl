from django import forms
from django.contrib.auth.models import User

from .access import PLANS


class SignupForm(forms.Form):
    username = forms.CharField(max_length=150, widget=forms.TextInput(attrs={"autocomplete": "username"}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={"autocomplete": "email"}))
    password = forms.CharField(
        min_length=6,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )
    password2 = forms.CharField(
        label="Confirm password",
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("This username is already taken.")
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("This email is already registered.")
        return email

    def clean(self):
        data = super().clean()
        if data.get("password") and data.get("password2") and data["password"] != data["password2"]:
            self.add_error("password2", "Passwords do not match.")
        return data


class UtrForm(forms.Form):
    plan = forms.ChoiceField(choices=[(k, f"{v['label']} — ₹{v['amount']}") for k, v in PLANS.items()])
    utr = forms.CharField(
        min_length=6,
        max_length=64,
        label="UPI / UTR number",
        widget=forms.TextInput(attrs={"placeholder": "GPay / PhonePe Transaction ID"}),
    )
    note = forms.CharField(required=False, max_length=200, widget=forms.TextInput(attrs={"placeholder": "Optional"}))

    def clean_utr(self):
        return self.cleaned_data["utr"].strip().replace(" ", "")
