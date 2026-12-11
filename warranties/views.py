from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import login as auth_login
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone

from .forms import RegisterForm, WarrantyItemForm, ServiceRecordForm
from .models import WarrantyItem


# ==========================
# USER REGISTRATION
# ==========================

def register(request):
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

    products = WarrantyItem.objects.filter(
        user=request.user
    )

    total_products = products.count()

    active_warranties = products.filter(
        warranty_end_date__gt=today + timedelta(days=30)
    ).count()

    expired_warranties = products.filter(
        warranty_end_date__lt=today
    ).count()

    expiring_soon = products.filter(
        warranty_end_date__gte=today,
        warranty_end_date__lte=today + timedelta(days=30)
    ).count()

    recent_products = products.order_by('-created_at')[:5]

    upcoming_products = WarrantyItem.objects.filter(
        user=request.user,
        warranty_end_date__gte=today,
        warranty_end_date__lte=today + timedelta(days=30)
    ).order_by('warranty_end_date')

    context = {
        'total_products': total_products,
        'active_warranties': active_warranties,
        'expired_warranties': expired_warranties,
        'expiring_soon': expiring_soon,
        'recent_products': recent_products,
        'upcoming_products': upcoming_products,
    }

    return render(request, 'dashboard.html', context)


# ==========================
# ADD PRODUCT
# ==========================

@login_required
def add_product(request):
    if request.method == 'POST':
        form = WarrantyItemForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():
            product = form.save(commit=False)
            product.user = request.user
            product.save()

            messages.success(
                request,
                'Product added successfully!'
            )

            return redirect('dashboard')
    else:
        form = WarrantyItemForm()

    return render(
        request,
        'product_form.html',
        {'form': form}
    )


# ==========================
# PRODUCT LIST + SEARCH
# ==========================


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

    return render(
        request,
        'product_list.html',
        {
            'products': products,
            'query': query,
            'selected_category': category,
            'categories': WarrantyItem.CATEGORY_CHOICES,
        }
    )

# ==========================
# PRODUCT DETAILS
# ==========================

@login_required
def product_detail(request, pk):
    product = get_object_or_404(
        WarrantyItem,
        pk=pk,
        user=request.user
    )

    service_records = product.service_records.all()

    return render(
        request,
        'product_detail.html',
        {
            'product': product,
            'service_records': service_records
        }
    )


# ==========================
# EDIT PRODUCT
# ==========================

@login_required
def edit_product(request, pk):
    product = get_object_or_404(
        WarrantyItem,
        pk=pk,
        user=request.user
    )

    if request.method == 'POST':
        form = WarrantyItemForm(
            request.POST,
            request.FILES,
            instance=product
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Product updated successfully!'
            )

            return redirect(
                'product_detail',
                pk=product.pk
            )
    else:
        form = WarrantyItemForm(instance=product)

    return render(
        request,
        'product_form.html',
        {
            'form': form,
            'edit_mode': True,
            'product': product
        }
    )
def home(request):
    return render(request, 'home.html')


# ==========================
# DELETE PRODUCT
# ==========================

@login_required
def delete_product(request, pk):
    product = get_object_or_404(
        WarrantyItem,
        pk=pk,
        user=request.user
    )

    if request.method == 'POST':
        product.delete()

        messages.success(
            request,
            'Product deleted successfully!'
        )

        return redirect('product_list')

    return render(
        request,
        'product_confirm_delete.html',
        {'product': product}
    )


# ==========================
# EXPIRY RADAR
# ==========================

@login_required
def expiry_radar(request):
    today = timezone.localdate()

    upcoming_products = WarrantyItem.objects.filter(
        user=request.user,
        warranty_end_date__gte=today,
        warranty_end_date__lte=today + timedelta(days=30)
    ).order_by('warranty_end_date')

    expired_products = WarrantyItem.objects.filter(
        user=request.user,
        warranty_end_date__lt=today
    ).order_by('-warranty_end_date')

    return render(
        request,
        'expiry_radar.html',
        {
            'upcoming_products': upcoming_products,
            'expired_products': expired_products,
        }
    )


# ==========================
# ADD SERVICE RECORD
# ==========================

@login_required
def add_service_record(request, pk):
    product = get_object_or_404(
        WarrantyItem,
        pk=pk,
        user=request.user
    )

    if request.method == 'POST':
        form = ServiceRecordForm(request.POST)

        if form.is_valid():
            service = form.save(commit=False)
            service.warranty_item = product
            service.save()

            messages.success(
                request,
                'Service record added successfully!'
            )

            return redirect(
                'product_detail',
                pk=product.pk
            )
    else:
        form = ServiceRecordForm()

    return render(
        request,
        'service_record_form.html',
        {
            'form': form,
            'product': product
        }
    )
