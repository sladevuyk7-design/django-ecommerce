"""Forms used to validate account, store, product and review input."""

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import Product, Review, Store

User = get_user_model()


class RegisterForm(UserCreationForm):
    """Create a user account and collect the user's application role."""

    email = forms.EmailField(required=True)
    role = forms.ChoiceField(choices=User.Role.choices, label="Account type")

    class Meta:
        """Specify the custom user model fields displayed at registration."""

        model = User
        fields = ["username", "email", "role", "password1", "password2"]

    def clean_email(self):
        """Normalise the email and reject addresses that are already registered.

        The comparison is case-insensitive so ``Sam@x.com`` and ``sam@x.com``
        cannot both exist; invoices and password resets rely on unique emails.
        """
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with that email address already exists.")
        return email

    def save(self, commit=True):
        """Save the account with the validated email and role."""
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.role = self.cleaned_data["role"]
        if commit:
            user.save()
        return user


class StoreForm(forms.ModelForm):
    """Validate editable storefront details."""

    class Meta:
        """Expose only fields vendors may edit."""

        model = Store
        fields = ["name", "description"]


class ProductForm(forms.ModelForm):
    """Validate product details entered by a vendor."""

    class Meta:
        """Expose product fields that vendors may manage."""

        model = Product
        fields = ["name", "description", "price", "stock"]


class ReviewForm(forms.ModelForm):
    """Validate a product rating and review comment."""

    class Meta:
        """Restrict review input to rating and comment."""

        model = Review
        fields = ["rating", "comment"]
        widgets = {"rating": forms.NumberInput(attrs={"min": 1, "max": 5})}
