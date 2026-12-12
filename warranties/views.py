import mimetypes
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import login as auth_login
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import RegisterForm, ServiceRecordForm, WarrantyItemForm
from .models import ServiceRecord, WarrantyItem

EXPIRING_SOON_DAYS = 30
PRODUCTS_PER_PAGE = 12


# ==========================
# PUBLIC PAGES
# ==========================

def home(request):
    return render(request, 'home.html')


def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = RegisterForm(request.POST)

        if form.is_valid():
            user = form.save()
            auth_login(request, user)
            return redirect('dashboard')
    else:
        form = RegisterForm()

    return render(
        request,
        'registration/register.html',
        {'form': form}
    )


# ==========================
# DASHBOARD
# ==========================

@login_required
def dashboard(request):
    today = timezone.localdate()
    soon = today + timedelta(days=EXPIRING_SOON_DAYS)

    products = WarrantyItem.objects.filter(user=request.user)

    # One query for all four counters.
    stats = products.aggregate(
        total=Count('pk'),
        active=Count('pk', filter=Q(warranty_end_date__gt=soon)),
        expired=Count('pk', filter=Q(warranty_end_date__lt=today)),
        expiring=Count(
            'pk',
            filter=Q(warranty_end_date__gte=today, warranty_end_date__lte=soon)
        ),
    )

    upcoming_products = list(
        products.filter(
            warranty_end_date__gte=today,
            warranty_end_date__lte=soon
        ).order_by('warranty_end_date')
    )

    context = {
        'total_products': stats['total'],
        'active_warranties': stats['active'],
        'expired_warranties': stats['expired'],
        'expiring_soon': stats['expiring'],
        'recent_products': products.order_by('-created_at')[:5],
        'upcoming_products': upcoming_products,
    }

    return render(request, 'dashboard.html', context)


# ==========================
# PRODUCTS
# ==========================

@login_required
def add_product(request):
    if request.method == 'POST':
        form = WarrantyItemForm(request.POST, request.FILES)

        if form.is_valid():
            product = form.save(commit=False)
            product.user = request.user
            product.save()

            messages.success(request, 'Product added successfully!')

            return redirect('dashboard')
    else:
        form = WarrantyItemForm()

    return render(request, 'product_form.html', {'form': form})


@login_required
def product_list(request):
    query = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()

    products = WarrantyItem.objects.filter(user=request.user)

    if query:
        products = products.filter(
            Q(product_name__icontains=query) |
            Q(brand__icontains=query)
        )

    if category:
        products = products.filter(category=category)

    page_obj = Paginator(products, PRODUCTS_PER_PAGE).get_page(
        request.GET.get('page')
    )

    # Keep the search/filter when moving between pages.
    params = request.GET.copy()
    params.pop('page', None)

    return render(
        request,
        'product_list.html',
        {
            'products': page_obj,
            'page_obj': page_obj,
            'querystring': params.urlencode(),
            'query': query,
            'selected_category': category,
            'categories': WarrantyItem.CATEGORY_CHOICES,
        }
    )


@login_required
def product_detail(request, pk):
    product = get_object_or_404(WarrantyItem, pk=pk, user=request.user)

    return render(
        request,
        'product_detail.html',
        {
            'product': product,
            'service_records': product.service_records.all(),
        }
    )


@login_required
def edit_product(request, pk):
    product = get_object_or_404(WarrantyItem, pk=pk, user=request.user)

    if request.method == 'POST':
        form = WarrantyItemForm(request.POST, request.FILES, instance=product)

        if form.is_valid():
            form.save()

            messages.success(request, 'Product updated successfully!')

            return redirect('product_detail', pk=product.pk)
    else:
        form = WarrantyItemForm(instance=product)

    return render(
        request,
        'product_form.html',
        {
            'form': form,
            'edit_mode': True,
            'product': product,
        }
    )


@login_required
def delete_product(request, pk):
    product = get_object_or_404(WarrantyItem, pk=pk, user=request.user)

    if request.method == 'POST':
        # The receipt file is removed by the post_delete signal in models.py.
        product.delete()

        messages.success(request, 'Product deleted successfully!')

        return redirect('product_list')

    return render(request, 'product_confirm_delete.html', {'product': product})


@login_required
def receipt_download(request, pk):
    """Serve a receipt only to the user who owns it."""
    product = get_object_or_404(WarrantyItem, pk=pk, user=request.user)

    if not product.receipt:
        raise Http404('No receipt uploaded.')

    try:
        file_handle = product.receipt.open('rb')
    except FileNotFoundError:
        raise Http404('Receipt file is missing.')

    content_type = mimetypes.guess_type(product.receipt.name)[0] or 'application/octet-stream'

    response = FileResponse(file_handle, content_type=content_type)
    response['X-Content-Type-Options'] = 'nosniff'
    response['Cache-Control'] = 'private, no-store'
    return response


# ==========================
# EXPIRY RADAR
# ==========================

@login_required
def expiry_radar(request):
    today = timezone.localdate()
    soon = today + timedelta(days=EXPIRING_SOON_DAYS)

    products = WarrantyItem.objects.filter(user=request.user)

    return render(
        request,
        'expiry_radar.html',
        {
            'upcoming_products': products.filter(
                warranty_end_date__gte=today,
                warranty_end_date__lte=soon
            ).order_by('warranty_end_date'),
            'expired_products': products.filter(
                warranty_end_date__lt=today
            ).order_by('-warranty_end_date'),
        }
    )


# ==========================
# SERVICE RECORDS
# ==========================

@login_required
def add_service_record(request, pk):
    product = get_object_or_404(WarrantyItem, pk=pk, user=request.user)

    if request.method == 'POST':
        form = ServiceRecordForm(request.POST, warranty_item=product)

        if form.is_valid():
            service = form.save(commit=False)
            service.warranty_item = product
            service.save()

            messages.success(request, 'Service record added successfully!')

            return redirect('product_detail', pk=product.pk)
    else:
        form = ServiceRecordForm(warranty_item=product)

    return render(
        request,
        'service_record_form.html',
        {'form': form, 'product': product}
    )


def _get_service_record(request, pk, service_pk):
    return get_object_or_404(
        ServiceRecord.objects.select_related('warranty_item'),
        pk=service_pk,
        warranty_item__pk=pk,
        warranty_item__user=request.user,
    )


@login_required
def edit_service_record(request, pk, service_pk):
    service = _get_service_record(request, pk, service_pk)
    product = service.warranty_item

    if request.method == 'POST':
        form = ServiceRecordForm(request.POST, instance=service, warranty_item=product)

        if form.is_valid():
            form.save()

            messages.success(request, 'Service record updated successfully!')

            return redirect('product_detail', pk=product.pk)
    else:
        form = ServiceRecordForm(instance=service, warranty_item=product)

    return render(
        request,
        'service_record_form.html',
        {'form': form, 'product': product, 'edit_mode': True}
    )


@login_required
def delete_service_record(request, pk, service_pk):
    service = _get_service_record(request, pk, service_pk)
    product = service.warranty_item

    if request.method == 'POST':
        service.delete()

        messages.success(request, 'Service record deleted successfully!')

        return redirect('product_detail', pk=product.pk)

    return render(
        request,
        'service_record_confirm_delete.html',
        {'service': service, 'product': product}
    )
