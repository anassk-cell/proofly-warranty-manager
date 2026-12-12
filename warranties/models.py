import uuid
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, MinValueValidator
from django.db import models, transaction
from django.db.models.signals import post_delete, pre_save
from django.dispatch import receiver
from django.utils import timezone

from .validators import ALLOWED_RECEIPT_EXTENSIONS


def receipt_upload_path(instance, filename):
    """Store receipts under a random name so original filenames can't be guessed."""
    extension = filename.rsplit('.', 1)[-1].lower() if '.' in filename else 'bin'
    return f'receipts/{instance.user_id}/{uuid.uuid4().hex}.{extension}'


class WarrantyItem(models.Model):

    CATEGORY_CHOICES = [
        ('Electronics', 'Electronics'),
        ('Home Appliances', 'Home Appliances'),
        ('Accessories', 'Accessories'),
        ('Other', 'Other'),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='warranty_items'
    )

    product_name = models.CharField(max_length=150)

    brand = models.CharField(max_length=100)

    category = models.CharField(
        max_length=50,
        choices=CATEGORY_CHOICES
    )

    purchase_date = models.DateField()

    warranty_end_date = models.DateField()

    receipt = models.FileField(
        upload_to=receipt_upload_path,
        blank=True,
        null=True,
        validators=[FileExtensionValidator(ALLOWED_RECEIPT_EXTENSIONS)],
    )

    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['warranty_end_date']
        indexes = [
            models.Index(fields=['user', 'warranty_end_date']),
        ]

    def __str__(self):
        return f"{self.product_name} - {self.brand}"

    def clean(self):
        errors = {}

        if self.purchase_date and self.purchase_date > timezone.localdate():
            errors['purchase_date'] = 'Purchase date cannot be in the future.'

        if self.purchase_date and self.warranty_end_date:
            if self.warranty_end_date < self.purchase_date:
                errors['warranty_end_date'] = (
                    'Warranty end date cannot be before purchase date.'
                )

        if errors:
            raise ValidationError(errors)

    @property
    def days_remaining(self):
        return (self.warranty_end_date - timezone.localdate()).days

    @property
    def warranty_status(self):
        days = self.days_remaining
        if days < 0:
            return "Expired"
        if days <= 30:
            return "Expiring Soon"
        return "Active"

    @property
    def warranty_progress(self):
        total_days = (self.warranty_end_date - self.purchase_date).days

        if total_days <= 0:
            return 100

        elapsed_days = (timezone.localdate() - self.purchase_date).days
        progress = (elapsed_days / total_days) * 100

        return max(0, min(100, round(progress)))


class ServiceRecord(models.Model):

    warranty_item = models.ForeignKey(
        WarrantyItem,
        on_delete=models.CASCADE,
        related_name='service_records'
    )

    service_date = models.DateField()

    service_center = models.CharField(max_length=150)

    description = models.TextField()

    cost = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(Decimal('0'))],
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-service_date']

    def __str__(self):
        return f"Service: {self.warranty_item.product_name}"


# ---------------------------------------------------------------------------
# Keep the receipt storage free of orphaned files
# ---------------------------------------------------------------------------

def _delete_stored_file(file_field_file):
    """Delete a stored file after the surrounding transaction commits."""
    if not file_field_file or not file_field_file.name:
        return
    storage, name = file_field_file.storage, file_field_file.name
    transaction.on_commit(lambda: storage.delete(name))


@receiver(pre_save, sender=WarrantyItem)
def delete_replaced_receipt(sender, instance, **kwargs):
    """When a receipt is replaced or cleared, remove the old file."""
    if not instance.pk:
        return
    try:
        old = sender.objects.get(pk=instance.pk).receipt
    except sender.DoesNotExist:
        return
    if old and old.name != (instance.receipt.name if instance.receipt else None):
        _delete_stored_file(old)


@receiver(post_delete, sender=WarrantyItem)
def delete_receipt_with_item(sender, instance, **kwargs):
    """When an item is deleted (directly or by cascade), remove its receipt."""
    _delete_stored_file(instance.receipt)
