from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    workspace_name = forms.CharField(
        max_length=120, required=False, help_text="Leave blank to use a name based on your username."
    )

    class Meta:
        model = User
        fields = ["username", "email", "workspace_name"]
