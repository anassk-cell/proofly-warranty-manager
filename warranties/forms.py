from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import WarrantyItem, ServiceRecord

class WarrantyItemForm(forms.ModelForm):

    def clean(self):
        cleaned_data = super().clean()

        purchase_date = cleaned_data.get('purchase_date')
        warranty_end_date = cleaned_data.get('warranty_end_date')

        if purchase_date and warranty_end_date:
            if warranty_end_date < purchase_date:
                self.add_error(
                    'warranty_end_date',
                    'Warranty end date cannot be before purchase date.'
                )

        return cleaned_data

    def clean_receipt(self):
        receipt = self.cleaned_data.get('receipt')

        if receipt:
            allowed_extensions = ['.pdf', '.jpg', '.jpeg', '.png']
            extension = receipt.name.lower().rsplit('.', 1)[-1]

            if f'.{extension}' not in allowed_extensions:
                raise forms.ValidationError(
                    'Only PDF, JPG, JPEG and PNG files are allowed.'
                )

            if receipt.size > 5 * 1024 * 1024:
                raise forms.ValidationError(
                    'File size must not exceed 5 MB.'
                )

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
                'class': 'form-control'
            }),

            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Additional product details'
            }),
        }

class RegisterForm(UserCreationForm):

    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your email'
        })
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

        widgets = {
            'username': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Choose a username'
            })
        }


class ServiceRecordForm(forms.ModelForm):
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
                'step': '0.01'
            }),
        }
