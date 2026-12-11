from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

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
        upload_to='receipts/%Y/%m/',
        blank=True,
        null=True
    )

    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['warranty_end_date']

    def __str__(self):
        return f"{self.product_name} - {self.brand}"

    @property
    def days_remaining(self):
        return (self.warranty_end_date - timezone.localdate()).days

    @property
    def warranty_status(self):
        if self.days_remaining < 0:
            return "Expired"
        elif self.days_remaining <= 30:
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
        default=0
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-service_date']

    def __str__(self):
        return f"Service: {self.warranty_item.product_name}"