from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='home'),

    # Authentication
    path('register/', views.register, name='register'),
    path(
        'login/',
        LoginView.as_view(
            template_name='registration/login.html',
            redirect_authenticated_user=True,
        ),
        name='login'
    ),
    path('logout/', LogoutView.as_view(), name='logout'),

    path('dashboard/', views.dashboard, name='dashboard'),

    # Products
    path('products/', views.product_list, name='product_list'),
    path('products/add/', views.add_product, name='add_product'),
    path('products/<int:pk>/', views.product_detail, name='product_detail'),
    path('products/<int:pk>/edit/', views.edit_product, name='edit_product'),
    path('products/<int:pk>/delete/', views.delete_product, name='delete_product'),
    path('products/<int:pk>/receipt/', views.receipt_download, name='receipt_download'),

    path('expiry-radar/', views.expiry_radar, name='expiry_radar'),

    # Service records
    path(
        'products/<int:pk>/add-service/',
        views.add_service_record,
        name='add_service_record'
    ),
    path(
        'products/<int:pk>/service/<int:service_pk>/edit/',
        views.edit_service_record,
        name='edit_service_record'
    ),
    path(
        'products/<int:pk>/service/<int:service_pk>/delete/',
        views.delete_service_record,
        name='delete_service_record'
    ),
]
