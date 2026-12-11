
from django.urls import path
from django.contrib.auth.views import LoginView
from . import views

urlpatterns = [
    path('', views.home, name='home'),

    path('register/', views.register, name='register'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path(
        'login/',
        LoginView.as_view(template_name='registration/login.html'),
        name='login'
    ),

    path('products/add/', views.add_product, name='add_product'),
    path('products/', views.product_list, name='product_list'),

    path(
        'products/<int:pk>/',
        views.product_detail,
        name='product_detail'
    ),
    path(
        'products/<int:pk>/edit/',
        views.edit_product,
        name='edit_product'
    ),
    path(
        'products/<int:pk>/delete/',
        views.delete_product,
        name='delete_product'
    ),

    path('expiry-radar/', views.expiry_radar, name='expiry_radar'),

    path(
        'products/<int:pk>/add-service/',
        views.add_service_record,
        name='add_service_record'
    ),
]
