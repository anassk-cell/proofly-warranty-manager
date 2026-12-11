from django.contrib import admin
from .models import WarrantyItem, ServiceRecord

@admin.register(WarrantyItem)
class WarrantyItemAdmin(admin.ModelAdmin):

    list_display = (
        'product_name',
        'brand',
        'user',
        'purchase_date',
        'warranty_end_date',
    )

    list_filter = ('category', 'warranty_end_date')

    search_fields = ('product_name', 'brand', 'user__username')

@admin.register(ServiceRecord)
class ServiceRecordAdmin(admin.ModelAdmin):

    list_display = (
        'warranty_item',
        'service_date',
        'service_center',
        'cost',
    )

    list_filter = ('service_date',)