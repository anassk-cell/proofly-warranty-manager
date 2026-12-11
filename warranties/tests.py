from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import WarrantyItem


class WarrantyItemPropertyTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='proofly-test',
            password='Test-password-123!'
        )
        today = timezone.localdate()
        self.product = WarrantyItem.objects.create(
            user=self.user,
            product_name='Test Laptop',
            brand='Example',
            category='Electronics',
            purchase_date=today - timedelta(days=30),
            warranty_end_date=today + timedelta(days=335),
        )

    def test_warranty_progress_is_available_on_model(self):
        self.assertGreaterEqual(self.product.warranty_progress, 0)
        self.assertLessEqual(self.product.warranty_progress, 100)

    def test_days_remaining_is_calculated(self):
        self.assertEqual(self.product.days_remaining, 335)

    def test_warranty_status_is_active(self):
        self.assertEqual(self.product.warranty_status, 'Active')


class ProoflyPageTests(TestCase):
    def test_home_page_loads_for_anonymous_user(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)

    def test_login_page_loads(self):
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 302)

    def test_expiry_radar_loads_for_logged_in_user(self):
        user = User.objects.create_user(
            username='radar-test',
            password='Test-password-123!'
        )
        self.client.force_login(user)
        response = self.client.get(reverse('expiry_radar'))
        self.assertEqual(response.status_code, 200)
