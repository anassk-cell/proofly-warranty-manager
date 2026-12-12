import shutil
import tempfile
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import ServiceRecord, WarrantyItem

PDF_BYTES = b'%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n'
PNG_BYTES = b'\x89PNG\r\n\x1a\n' + b'\x00' * 32
JPG_BYTES = b'\xff\xd8\xff\xe0' + b'\x00' * 32

TEST_PASSWORD = 'Test-password-123!'

# The test client talks plain HTTP, so disable the HTTPS-only production settings.
INSECURE_TEST_SETTINGS = dict(
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
    # A fast hasher keeps the suite quick; production still uses Django's default.
    PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'],
)

TEMP_MEDIA = tempfile.mkdtemp(prefix='proofly-test-media-')


def make_item(user, **overrides):
    today = timezone.localdate()
    data = dict(
        user=user,
        product_name='Test Laptop',
        brand='Example',
        category='Electronics',
        purchase_date=today - timedelta(days=30),
        warranty_end_date=today + timedelta(days=335),
    )
    data.update(overrides)
    return WarrantyItem.objects.create(**data)


def product_post_data(**overrides):
    today = timezone.localdate()
    data = {
        'product_name': 'Phone',
        'brand': 'Acme',
        'category': 'Electronics',
        'purchase_date': (today - timedelta(days=10)).isoformat(),
        'warranty_end_date': (today + timedelta(days=355)).isoformat(),
        'notes': '',
    }
    data.update(overrides)
    return data


@override_settings(MEDIA_ROOT=TEMP_MEDIA, **INSECURE_TEST_SETTINGS)
class ProoflyTestCase(TestCase):
    """Base class: isolated media folder and HTTP-friendly settings."""

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.user = User.objects.create_user('alice', 'alice@example.com', TEST_PASSWORD)
        self.other = User.objects.create_user('bob', 'bob@example.com', TEST_PASSWORD)
        self.client.force_login(self.user)


# ---------------------------------------------------------------------------
# Model logic
# ---------------------------------------------------------------------------

class WarrantyItemPropertyTests(ProoflyTestCase):

    def test_days_remaining_is_calculated(self):
        self.assertEqual(make_item(self.user).days_remaining, 335)

    def test_status_boundaries(self):
        today = timezone.localdate()
        cases = {
            -1: 'Expired',
            0: 'Expiring Soon',
            30: 'Expiring Soon',
            31: 'Active',
        }
        for offset, expected in cases.items():
            with self.subTest(offset=offset):
                item = make_item(self.user, warranty_end_date=today + timedelta(days=offset))
                self.assertEqual(item.warranty_status, expected)

    def test_progress_is_clamped_between_0_and_100(self):
        today = timezone.localdate()
        expired = make_item(
            self.user,
            purchase_date=today - timedelta(days=400),
            warranty_end_date=today - timedelta(days=10),
        )
        self.assertEqual(expired.warranty_progress, 100)

        same_day = make_item(self.user, purchase_date=today, warranty_end_date=today)
        self.assertEqual(same_day.warranty_progress, 100)

        fresh = make_item(
            self.user,
            purchase_date=today,
            warranty_end_date=today + timedelta(days=100),
        )
        self.assertEqual(fresh.warranty_progress, 0)

    def test_progress_midway(self):
        today = timezone.localdate()
        item = make_item(
            self.user,
            purchase_date=today - timedelta(days=50),
            warranty_end_date=today + timedelta(days=50),
        )
        self.assertEqual(item.warranty_progress, 50)


# ---------------------------------------------------------------------------
# Public pages and authentication
# ---------------------------------------------------------------------------

class PublicPageTests(ProoflyTestCase):

    def setUp(self):
        super().setUp()
        self.client.logout()

    def test_home_page_loads_for_anonymous_user(self):
        self.assertEqual(self.client.get(reverse('home')).status_code, 200)

    def test_login_page_loads(self):
        self.assertEqual(self.client.get(reverse('login')).status_code, 200)

    def test_register_page_loads(self):
        self.assertEqual(self.client.get(reverse('register')).status_code, 200)

    def test_protected_pages_redirect_anonymous_users_to_login(self):
        item = make_item(self.user)
        urls = [
            reverse('dashboard'),
            reverse('product_list'),
            reverse('add_product'),
            reverse('expiry_radar'),
            reverse('product_detail', args=[item.pk]),
            reverse('edit_product', args=[item.pk]),
            reverse('delete_product', args=[item.pk]),
            reverse('receipt_download', args=[item.pk]),
            reverse('add_service_record', args=[item.pk]),
        ]
        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response['Location'].startswith(reverse('login')))

    def test_media_files_are_not_publicly_served(self):
        self.assertEqual(self.client.get('/media/receipts/anything.pdf').status_code, 404)

    def test_removed_default_auth_urls_do_not_exist(self):
        self.assertEqual(self.client.get('/accounts/password_reset/').status_code, 404)


class RegistrationTests(ProoflyTestCase):

    def setUp(self):
        super().setUp()
        self.client.logout()

    def register(self, username='newuser', email='new@example.com'):
        return self.client.post(reverse('register'), {
            'username': username,
            'email': email,
            'password1': 'Str0ng-pass-99',
            'password2': 'Str0ng-pass-99',
        })

    def test_registration_creates_user_and_logs_in(self):
        response = self.register()
        self.assertRedirects(response, reverse('dashboard'))
        user = User.objects.get(username='newuser')
        self.assertEqual(user.email, 'new@example.com')
        self.assertEqual(self.client.get(reverse('dashboard')).status_code, 200)

    def test_duplicate_email_is_rejected_case_insensitively(self):
        self.register()
        self.client.logout()
        response = self.register(username='second', email='NEW@Example.com')
        self.assertEqual(response.status_code, 200)
        self.assertFormError(response.context['form'], 'email',
                             'An account with this email address already exists.')
        self.assertFalse(User.objects.filter(username='second').exists())

    def test_logged_in_user_is_redirected_away_from_register(self):
        self.client.force_login(self.user)
        self.assertRedirects(self.client.get(reverse('register')), reverse('dashboard'))

    def test_logout_requires_post(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        response = self.client.post(reverse('logout'))
        self.assertRedirects(response, reverse('login'))

    def test_login_works(self):
        self.client.logout()
        response = self.client.post(reverse('login'), {
            'username': 'alice', 'password': TEST_PASSWORD,
        })
        self.assertRedirects(response, reverse('dashboard'))


# ---------------------------------------------------------------------------
# Ownership / privacy
# ---------------------------------------------------------------------------

class OwnershipTests(ProoflyTestCase):

    def setUp(self):
        super().setUp()
        self.item = make_item(self.other, product_name='Bobs Secret TV')
        self.service = ServiceRecord.objects.create(
            warranty_item=self.item,
            service_date=timezone.localdate(),
            service_center='Bob Repairs',
            description='Fix',
            cost=Decimal('10'),
        )

    def test_other_users_product_returns_404_everywhere(self):
        pk = self.item.pk
        urls = [
            reverse('product_detail', args=[pk]),
            reverse('edit_product', args=[pk]),
            reverse('delete_product', args=[pk]),
            reverse('receipt_download', args=[pk]),
            reverse('add_service_record', args=[pk]),
            reverse('edit_service_record', args=[pk, self.service.pk]),
            reverse('delete_service_record', args=[pk, self.service.pk]),
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 404)
                self.assertEqual(self.client.post(url, {}).status_code, 404)

        self.assertTrue(WarrantyItem.objects.filter(pk=pk).exists())
        self.assertTrue(ServiceRecord.objects.filter(pk=self.service.pk).exists())

    def test_lists_only_show_own_products(self):
        make_item(self.user, product_name='Alices Laptop')
        for name in ('product_list', 'dashboard'):
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertContains(response, 'Alices Laptop')
                self.assertNotContains(response, 'Bobs Secret TV')

        # Bob's item expires far in the future, but must never leak on the radar either.
        self.assertNotContains(self.client.get(reverse('expiry_radar')), 'Bobs Secret TV')

    def test_cannot_reach_service_record_through_wrong_product(self):
        mine = make_item(self.user)
        url = reverse('edit_service_record', args=[mine.pk, self.service.pk])
        self.assertEqual(self.client.get(url).status_code, 404)


# ---------------------------------------------------------------------------
# Product CRUD and validation
# ---------------------------------------------------------------------------

class ProductCrudTests(ProoflyTestCase):

    def test_add_product(self):
        response = self.client.post(reverse('add_product'), product_post_data())
        self.assertRedirects(response, reverse('dashboard'))
        item = WarrantyItem.objects.get(product_name='Phone')
        self.assertEqual(item.user, self.user)

    def test_end_date_before_purchase_is_rejected(self):
        today = timezone.localdate()
        response = self.client.post(reverse('add_product'), product_post_data(
            purchase_date=today.isoformat(),
            warranty_end_date=(today - timedelta(days=1)).isoformat(),
        ))
        self.assertEqual(response.status_code, 200)
        self.assertIn('warranty_end_date', response.context['form'].errors)
        self.assertFalse(WarrantyItem.objects.exists())

    def test_future_purchase_date_is_rejected(self):
        today = timezone.localdate()
        response = self.client.post(reverse('add_product'), product_post_data(
            purchase_date=(today + timedelta(days=5)).isoformat(),
            warranty_end_date=(today + timedelta(days=400)).isoformat(),
        ))
        self.assertIn('purchase_date', response.context['form'].errors)

    def test_edit_product(self):
        item = make_item(self.user)
        response = self.client.post(
            reverse('edit_product', args=[item.pk]),
            product_post_data(product_name='Renamed'),
        )
        self.assertRedirects(response, reverse('product_detail', args=[item.pk]))
        item.refresh_from_db()
        self.assertEqual(item.product_name, 'Renamed')

    def test_delete_requires_post(self):
        item = make_item(self.user)
        self.assertEqual(self.client.get(reverse('delete_product', args=[item.pk])).status_code, 200)
        self.assertTrue(WarrantyItem.objects.filter(pk=item.pk).exists())
        response = self.client.post(reverse('delete_product', args=[item.pk]))
        self.assertRedirects(response, reverse('product_list'))
        self.assertFalse(WarrantyItem.objects.filter(pk=item.pk).exists())

    def test_every_page_renders_for_a_user_with_data(self):
        item = make_item(self.user)
        service = ServiceRecord.objects.create(
            warranty_item=item, service_date=timezone.localdate(),
            service_center='Centre', description='Checked', cost=Decimal('5'),
        )
        urls = [
            reverse('dashboard'), reverse('product_list'), reverse('add_product'),
            reverse('expiry_radar'), reverse('product_detail', args=[item.pk]),
            reverse('edit_product', args=[item.pk]), reverse('delete_product', args=[item.pk]),
            reverse('add_service_record', args=[item.pk]),
            reverse('edit_service_record', args=[item.pk, service.pk]),
            reverse('delete_service_record', args=[item.pk, service.pk]),
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_success_message_is_shown_on_the_page_it_redirects_to(self):
        item = make_item(self.user)
        response = self.client.post(
            reverse('edit_product', args=[item.pk]), product_post_data(), follow=True,
        )
        self.assertContains(response, 'Product updated successfully!')


class DashboardAndRadarTests(ProoflyTestCase):

    def test_dashboard_counters_respect_boundaries(self):
        today = timezone.localdate()
        for offset in (-1, 0, 30, 31, 200):
            make_item(self.user, warranty_end_date=today + timedelta(days=offset),
                      purchase_date=today - timedelta(days=400))
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.context['total_products'], 5)
        self.assertEqual(response.context['expired_warranties'], 1)   # -1
        self.assertEqual(response.context['expiring_soon'], 2)        # 0, 30
        self.assertEqual(response.context['active_warranties'], 2)    # 31, 200
        self.assertEqual(len(response.context['upcoming_products']), 2)

    def test_expiry_radar_splits_upcoming_and_expired(self):
        today = timezone.localdate()
        make_item(self.user, product_name='Soon', warranty_end_date=today + timedelta(days=5))
        make_item(self.user, product_name='Gone', warranty_end_date=today - timedelta(days=5),
                  purchase_date=today - timedelta(days=100))
        make_item(self.user, product_name='Later', warranty_end_date=today + timedelta(days=100))
        response = self.client.get(reverse('expiry_radar'))
        self.assertEqual([p.product_name for p in response.context['upcoming_products']], ['Soon'])
        self.assertEqual([p.product_name for p in response.context['expired_products']], ['Gone'])


class ProductListTests(ProoflyTestCase):

    def test_search_and_category_filter(self):
        make_item(self.user, product_name='Galaxy Phone', brand='Samsung', category='Electronics')
        make_item(self.user, product_name='Mixer', brand='Bosch', category='Home Appliances')
        url = reverse('product_list')

        names = lambda r: [p.product_name for p in r.context['products']]
        self.assertEqual(names(self.client.get(url, {'q': 'samsung'})), ['Galaxy Phone'])
        self.assertEqual(names(self.client.get(url, {'category': 'Home Appliances'})), ['Mixer'])
        self.assertEqual(names(self.client.get(url, {'q': 'zzz'})), [])

    def test_pagination_keeps_filters(self):
        for i in range(15):
            make_item(self.user, product_name=f'Widget {i}', brand='Acme')
        response = self.client.get(reverse('product_list'), {'q': 'Widget'})
        self.assertEqual(len(response.context['products']), 12)
        self.assertContains(response, 'q=Widget&amp;page=2')

        page_two = self.client.get(reverse('product_list'), {'q': 'Widget', 'page': 2})
        self.assertEqual(len(page_two.context['products']), 3)

    def test_invalid_page_number_does_not_crash(self):
        make_item(self.user)
        self.assertEqual(self.client.get(reverse('product_list'), {'page': 'abc'}).status_code, 200)
        self.assertEqual(self.client.get(reverse('product_list'), {'page': 999}).status_code, 200)


# ---------------------------------------------------------------------------
# Receipts
# ---------------------------------------------------------------------------

class ReceiptTests(ProoflyTestCase):

    def upload(self, name, content, **extra):
        return self.client.post(
            reverse('add_product'),
            product_post_data(receipt=SimpleUploadedFile(name, content), **extra),
        )

    def test_valid_files_are_accepted(self):
        for name, content in (('r.pdf', PDF_BYTES), ('r.png', PNG_BYTES),
                              ('r.JPG', JPG_BYTES), ('r.jpeg', JPG_BYTES)):
            with self.subTest(name=name):
                WarrantyItem.objects.all().delete()
                self.assertEqual(self.upload(name, content).status_code, 302)
                self.assertTrue(WarrantyItem.objects.get().receipt)

    def test_disguised_file_is_rejected(self):
        response = self.upload('evil.pdf', b'<script>alert(1)</script>')
        self.assertEqual(response.status_code, 200)
        self.assertIn('receipt', response.context['form'].errors)
        self.assertFalse(WarrantyItem.objects.exists())

    def test_extension_must_match_content(self):
        response = self.upload('photo.png', PDF_BYTES)
        self.assertIn('receipt', response.context['form'].errors)

    def test_wrong_and_missing_extensions_are_rejected(self):
        for name in ('notes.txt', 'script.exe', 'noextension', 'archive.pdf.exe'):
            with self.subTest(name=name):
                response = self.upload(name, PDF_BYTES)
                self.assertEqual(response.status_code, 200)
                self.assertIn('receipt', response.context['form'].errors)

    def test_empty_file_is_rejected(self):
        self.assertIn('receipt', self.upload('empty.pdf', b'').context['form'].errors)

    def test_oversized_file_is_rejected(self):
        big = PDF_BYTES + b'0' * (5 * 1024 * 1024)
        self.assertIn('receipt', self.upload('big.pdf', big).context['form'].errors)

    def test_stored_filename_is_random_and_user_scoped(self):
        self.upload('my-private-invoice.pdf', PDF_BYTES)
        item = WarrantyItem.objects.get()
        self.assertNotIn('my-private-invoice', item.receipt.name)
        self.assertTrue(item.receipt.name.startswith(f'receipts/{self.user.pk}/'))
        self.assertTrue(item.receipt.name.endswith('.pdf'))

    def test_owner_can_download_receipt(self):
        self.upload('r.pdf', PDF_BYTES)
        item = WarrantyItem.objects.get()
        response = self.client.get(reverse('receipt_download', args=[item.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertEqual(response['X-Content-Type-Options'], 'nosniff')
        self.assertEqual(b''.join(response.streaming_content), PDF_BYTES)

    def test_other_user_cannot_download_receipt(self):
        self.upload('r.pdf', PDF_BYTES)
        item = WarrantyItem.objects.get()
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse('receipt_download', args=[item.pk])).status_code, 404)

    def test_item_without_receipt_returns_404(self):
        item = make_item(self.user)
        self.assertEqual(self.client.get(reverse('receipt_download', args=[item.pk])).status_code, 404)

    def test_missing_file_on_disk_returns_404(self):
        self.upload('r.pdf', PDF_BYTES)
        item = WarrantyItem.objects.get()
        Path(item.receipt.path).unlink()
        self.assertEqual(self.client.get(reverse('receipt_download', args=[item.pk])).status_code, 404)

    def test_editing_without_new_upload_keeps_existing_receipt(self):
        self.upload('r.pdf', PDF_BYTES)
        item = WarrantyItem.objects.get()
        path = Path(item.receipt.path)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse('edit_product', args=[item.pk]),
                             product_post_data(product_name='Edited'))
        item.refresh_from_db()
        self.assertEqual(item.product_name, 'Edited')
        self.assertTrue(path.exists())

    def test_replacing_receipt_deletes_old_file(self):
        self.upload('r.pdf', PDF_BYTES)
        item = WarrantyItem.objects.get()
        old_path = Path(item.receipt.path)
        self.assertTrue(old_path.exists())

        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse('edit_product', args=[item.pk]), product_post_data(
                receipt=SimpleUploadedFile('new.png', PNG_BYTES)))
        item.refresh_from_db()
        self.assertFalse(old_path.exists())
        self.assertTrue(Path(item.receipt.path).exists())

    def test_clearing_receipt_deletes_file(self):
        self.upload('r.pdf', PDF_BYTES)
        item = WarrantyItem.objects.get()
        path = Path(item.receipt.path)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse('edit_product', args=[item.pk]),
                             product_post_data(**{'receipt-clear': 'on'}))
        item.refresh_from_db()
        self.assertFalse(item.receipt)
        self.assertFalse(path.exists())

    def test_deleting_product_deletes_receipt_file(self):
        self.upload('r.pdf', PDF_BYTES)
        item = WarrantyItem.objects.get()
        path = Path(item.receipt.path)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse('delete_product', args=[item.pk]))
        self.assertFalse(path.exists())

    def test_deleting_user_deletes_receipt_files(self):
        self.upload('r.pdf', PDF_BYTES)
        path = Path(WarrantyItem.objects.get().receipt.path)
        with self.captureOnCommitCallbacks(execute=True):
            self.user.delete()
        self.assertFalse(path.exists())


# ---------------------------------------------------------------------------
# Service records
# ---------------------------------------------------------------------------

class ServiceRecordTests(ProoflyTestCase):

    def setUp(self):
        super().setUp()
        self.today = timezone.localdate()
        self.item = make_item(self.user, purchase_date=self.today - timedelta(days=100))
        self.add_url = reverse('add_service_record', args=[self.item.pk])

    def payload(self, **overrides):
        data = {
            'service_date': (self.today - timedelta(days=5)).isoformat(),
            'service_center': 'Centre',
            'description': 'Battery replaced',
            'cost': '499.50',
        }
        data.update(overrides)
        return data

    def test_add_service_record(self):
        response = self.client.post(self.add_url, self.payload())
        self.assertRedirects(response, reverse('product_detail', args=[self.item.pk]))
        record = self.item.service_records.get()
        self.assertEqual(record.cost, Decimal('499.50'))

    def test_negative_cost_is_rejected(self):
        response = self.client.post(self.add_url, self.payload(cost='-500'))
        self.assertIn('cost', response.context['form'].errors)
        self.assertFalse(ServiceRecord.objects.exists())

    def test_service_before_purchase_is_rejected(self):
        response = self.client.post(self.add_url, self.payload(
            service_date=(self.today - timedelta(days=200)).isoformat()))
        self.assertIn('service_date', response.context['form'].errors)

    def test_future_service_date_is_rejected(self):
        response = self.client.post(self.add_url, self.payload(
            service_date=(self.today + timedelta(days=2)).isoformat()))
        self.assertIn('service_date', response.context['form'].errors)

    def test_edit_service_record(self):
        record = ServiceRecord.objects.create(
            warranty_item=self.item, service_date=self.today, service_center='Old',
            description='x', cost=Decimal('1'))
        url = reverse('edit_service_record', args=[self.item.pk, record.pk])
        response = self.client.post(url, self.payload(service_center='New'))
        self.assertRedirects(response, reverse('product_detail', args=[self.item.pk]))
        record.refresh_from_db()
        self.assertEqual(record.service_center, 'New')

    def test_delete_service_record_requires_post(self):
        record = ServiceRecord.objects.create(
            warranty_item=self.item, service_date=self.today, service_center='C',
            description='x', cost=Decimal('1'))
        url = reverse('delete_service_record', args=[self.item.pk, record.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertTrue(ServiceRecord.objects.filter(pk=record.pk).exists())
        self.client.post(url)
        self.assertFalse(ServiceRecord.objects.filter(pk=record.pk).exists())
