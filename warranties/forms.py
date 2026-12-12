from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.files.uploadedfile import UploadedFile
from django.utils import timezone

from .models import ServiceRecord, WarrantyItem
from .validators import validate_receipt_file


class WarrantyItemForm(forms.ModelForm):
    """Create/edit a product. Date rules live in ``WarrantyItem.clean``."""

    def clean_receipt(self):
        receipt = self.cleaned_data.get('receipt')

        # Only freshly uploaded files need checking. When the receipt is
        # unchanged Django passes the stored file; when it is cleared, False.
        if isinstance(receipt, UploadedFile):
            validate_receipt_file(receipt)

        return receipt

    class Meta:
        model = WarrantyItem

        fields = [
            'product_name',
            'brand',
            'category',
            'purchase_date',
            'warranty_end_date',
            'receipt',
            'notes',
        ]

        widgets = {
            'product_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. Samsung Galaxy S25'
            }),

            'brand': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. Samsung'
            }),

            'category': forms.Select(attrs={
                'class': 'form-select'
            }),

            'purchase_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),

            'warranty_end_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),

            'receipt': forms.ClearableFileInput(attrs={
                'class': 'form-control',
                'accept': '.pdf,.jpg,.jpeg,.png'
            }),

            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Additional product details'
            }),
        }

        help_texts = {
            'receipt': 'PDF, JPG or PNG, up to 5 MB.',
        }


class RegisterForm(UserCreationForm):

    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'placeholder': 'Enter your email'
        })
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs['placeholder'] = 'Choose a username'
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                'An account with this email address already exists.'
            )

        return email


class ServiceRecordForm(forms.ModelForm):

    def __init__(self, *args, warranty_item=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.warranty_item = warranty_item or getattr(self.instance, 'warranty_item', None)

    def clean_service_date(self):
        service_date = self.cleaned_data['service_date']

        if service_date > timezone.localdate():
            raise forms.ValidationError('Service date cannot be in the future.')

        item = self.warranty_item
        if item is not None and service_date < item.purchase_date:
            raise forms.ValidationError(
                'Service date cannot be before the purchase date.'
            )

        return service_date

    class Meta:
        model = ServiceRecord
        fields = [
            'service_date',
            'service_center',
            'description',
            'cost',
        ]

        widgets = {
            'service_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'service_center': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter service centre'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Describe the service or repair'
            }),
            'cost': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter service cost',
                'step': '0.01',
                'min': '0'
            }),
        }
