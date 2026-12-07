from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from .models import Order


class UserRegistrationForm(UserCreationForm):
    """Customer sign-up form with name and unique email."""

    first_name = forms.CharField(max_length=80, required=True)
    last_name = forms.CharField(max_length=80, required=True)
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        placeholders = {
            'username': 'Choose a username',
            'first_name': 'First name',
            'last_name': 'Last name',
            'email': 'you@example.com',
            'password1': 'Create a strong password',
            'password2': 'Confirm your password',
        }
        for name, field in self.fields.items():
            field.widget.attrs.update({
                'class': 'form-input',
                'placeholder': placeholders.get(name, ''),
            })

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name'].strip()
        user.last_name = self.cleaned_data['last_name'].strip()
        if commit:
            user.save()
        return user


class UserLoginForm(AuthenticationForm):
    """Styled authentication form for existing customers."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({
            'class': 'form-input',
            'placeholder': 'Username',
            'autocomplete': 'username',
        })
        self.fields['password'].widget.attrs.update({
            'class': 'form-input',
            'placeholder': 'Password',
            'autocomplete': 'current-password',
        })


class CheckoutForm(forms.ModelForm):
    """Shipping and contact details collected during order placement."""

    class Meta:
        model = Order
        fields = (
            'full_name',
            'email',
            'phone',
            'address',
            'city',
            'postal_code',
            'country',
            'notes',
        )
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        placeholders = {
            'full_name': 'Full recipient name',
            'email': 'you@example.com',
            'phone': '+1 (555) 234-5678',
            'address': '123 Market Street, Apt 4B',
            'city': 'San Francisco',
            'postal_code': '94105',
            'country': 'United States',
            'notes': 'Delivery instructions (optional)',
        }
        for name, field in self.fields.items():
            field.widget.attrs.update({
                'class': 'form-input',
                'placeholder': placeholders.get(name, ''),
            })
