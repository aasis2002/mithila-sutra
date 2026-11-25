from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase, Client
from django.urls import reverse

from .models import (
    Category, Product, ProductImage, SiteSettings, ContactInquiry,
    StampReward, CustomerStampCard, StampRedemption
)


class WearWellModelTests(TestCase):
    def setUp(self):
        self.settings = SiteSettings.load()
        self.settings.whatsapp_number = "15550192834"
        self.settings.save()

        self.category = Category.objects.create(
            name="Tailored Suits",
            slug="tailored-suits",
            description="Italian tailored suiting"
        )
        self.product = Product.objects.create(
            name="Milano Silk Blazer",
            slug="milano-silk-blazer",
            category=self.category,
            sku="MSB-01",
            price=Decimal("450.00"),
            original_price=Decimal("500.00"),
            stock_status="in_stock",
            is_active=True,
            is_featured=True
        )

    def test_singleton_site_settings(self):
        settings_2 = SiteSettings.objects.create(site_name="Another Name")
        self.assertEqual(settings_2.pk, 1)
        self.assertEqual(SiteSettings.objects.count(), 1)

    def test_clean_whatsapp_number(self):
        self.settings.whatsapp_number = "+1 (555) 019-2834"
        self.settings.save()
        self.assertEqual(self.settings.clean_whatsapp_number(), "15550192834")

    def test_whatsapp_url_generation(self):
        url = self.product.get_whatsapp_url()
        self.assertTrue(url.startswith("https://wa.me/15550192834?text="))
        self.assertIn("Milano%20Silk%20Blazer", url)
        self.assertIn("%24450.00", url)

    def test_discount_percent(self):
        self.assertEqual(self.product.discount_percent, 10)


class WearWellStorefrontViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.settings = SiteSettings.load()
        self.category = Category.objects.create(name="Apparel", slug="apparel")
        self.product = Product.objects.create(
            name="Classic Cashmere Sweater",
            slug="classic-cashmere-sweater",
            category=self.category,
            price=Decimal("290.00"),
            stock_status="in_stock",
            is_active=True
        )

    def test_home_page(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "WearWell")
        self.assertContains(response, "Classic Cashmere Sweater")

    def test_product_list_page(self):
        response = self.client.get(reverse('product_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Classic Cashmere Sweater")

    def test_product_search(self):
        response = self.client.get(reverse('product_list'), {'q': 'Cashmere'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Classic Cashmere Sweater")

    def test_product_detail_page(self):
        response = self.client.get(reverse('product_detail', kwargs={'slug': self.product.slug}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Classic Cashmere Sweater")
        self.assertContains(response, "Inquire on WhatsApp")

    def test_category_detail_page(self):
        response = self.client.get(reverse('category_detail', kwargs={'slug': self.category.slug}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Classic Cashmere Sweater")

    def test_about_page(self):
        response = self.client.get(reverse('about'))
        self.assertEqual(response.status_code, 200)

    def test_contact_page_get(self):
        response = self.client.get(reverse('contact'))
        self.assertEqual(response.status_code, 200)

    def test_contact_page_post(self):
        data = {
            'name': 'Eleanor Vance',
            'email': 'eleanor@example.com',
            'phone': '+1 555 987 6543',
            'subject': 'Sizing question',
            'message': 'Hello, do you have size 40 available?'
        }
        response = self.client.post(reverse('contact'), data)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(ContactInquiry.objects.filter(email='eleanor@example.com').exists())

    def test_search_suggestions_api(self):
        response = self.client.get(reverse('search_suggestions_api'), {'q': 'Cash'})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(len(data['results']) >= 1)
        self.assertEqual(data['results'][0]['name'], "Classic Cashmere Sweater")


class WearWellDashboardTests(TestCase):
    def setUp(self):
        self.client = Client()
        User = get_user_model()
        self.staff_user = User.objects.create_user(
            username='staffadmin',
            password='securepassword123',
            is_staff=True
        )
        self.regular_user = User.objects.create_user(
            username='regularuser',
            password='userpassword123',
            is_staff=False
        )

    def test_dashboard_login_redirect_unauthenticated(self):
        response = self.client.get(reverse('dashboard_home'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('dashboard_login'), response.url)

    def test_dashboard_access_staff_user(self):
        self.client.login(username='staffadmin', password='securepassword123')
        response = self.client.get(reverse('dashboard_home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Dashboard Overview")

    def test_dashboard_access_denied_regular_user(self):
        self.client.login(username='regularuser', password='userpassword123')
        response = self.client.get(reverse('dashboard_home'))
        self.assertEqual(response.status_code, 302)

    def test_dashboard_stamp_cards_list_staff(self):
        self.client.login(username='staffadmin', password='securepassword123')
        card = CustomerStampCard.objects.create(
            customer_name="Aarav Sharma",
            phone_number="9841234567",
            current_stamps=4
        )
        response = self.client.get(reverse('dashboard_stamp_cards'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Aarav Sharma")
        self.assertContains(response, "9841234567")

    def test_dashboard_stamp_card_create(self):
        self.client.login(username='staffadmin', password='securepassword123')
        data = {
            'customer_name': 'Deepa Karki',
            'phone_number': '9812345678',
            'email': 'deepa@example.com',
            'current_stamps': 2,
            'status': 'active',
            'google_review_verified': True,
            'notes': 'Verified 5-star review via WhatsApp'
        }
        response = self.client.post(reverse('dashboard_stamp_card_create'), data)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(CustomerStampCard.objects.filter(phone_number='9812345678').exists())
        card = CustomerStampCard.objects.get(phone_number='9812345678')
        self.assertTrue(card.google_review_verified)

    def test_dashboard_stamp_card_adjust(self):
        self.client.login(username='staffadmin', password='securepassword123')
        card = CustomerStampCard.objects.create(
            customer_name="Kritika Roy",
            phone_number="9809876543",
            current_stamps=5
        )
        # Increment
        response = self.client.post(reverse('dashboard_stamp_card_adjust', kwargs={'pk': card.pk}), {
            'action': 'increment'
        })
        self.assertEqual(response.status_code, 302)
        card.refresh_from_db()
        self.assertEqual(card.current_stamps, 6)

        # Decrement
        response = self.client.post(reverse('dashboard_stamp_card_adjust', kwargs={'pk': card.pk}), {
            'action': 'decrement'
        })
        self.assertEqual(response.status_code, 302)
        card.refresh_from_db()
        self.assertEqual(card.current_stamps, 5)

    def test_dashboard_stamp_rewards_list_and_edit(self):
        self.client.login(username='staffadmin', password='securepassword123')
        reward = StampReward.objects.create(
            stamp_number=5,
            title="Aroma Candle Tin",
            subtitle="रू 1,850 Gift",
            icon="🎁",
            is_milestone_reward=True,
            reward_value_npr="रू 1,850",
            reward_description="Complimentary candle tin",
            is_active=True
        )
        response = self.client.get(reverse('dashboard_stamp_rewards'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Aroma Candle Tin")

        # Edit the reward
        edit_data = {
            'stamp_number': 5,
            'title': 'Deluxe Soy Wax Candle Gift',
            'subtitle': 'रू 2,000 Luxury Gift',
            'icon': '🕯️',
            'is_milestone_reward': True,
            'reward_value_npr': 'रू 2,000',
            'reward_description': 'Upgraded luxury 50-hour botanical candle tin',
            'is_active': True,
            'order': 5
        }
        response = self.client.post(reverse('dashboard_stamp_reward_edit', kwargs={'pk': reward.pk}), edit_data)
        self.assertEqual(response.status_code, 302)
        reward.refresh_from_db()
        self.assertEqual(reward.title, "Deluxe Soy Wax Candle Gift")
        self.assertEqual(reward.reward_value_npr, "रू 2,000")

        # Public storefront reflects the edited reward
        store_response = self.client.get(reverse('stamp_card'))
        self.assertEqual(store_response.status_code, 200)
        self.assertContains(store_response, "Deluxe Soy Wax Candle Gift")


class StampCardStorefrontTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.reward_1 = StampReward.objects.create(
            stamp_number=1,
            title="Google Review Bonus",
            subtitle="Instant Bonus",
            icon="⭐",
            is_milestone_reward=True,
            reward_value_npr="रू 500 Voucher",
            is_active=True
        )
        self.reward_5 = StampReward.objects.create(
            stamp_number=5,
            title="Free Candle Tin",
            subtitle="रू 1,850 Gift",
            icon="🎁",
            is_milestone_reward=True,
            reward_value_npr="रू 1,850",
            is_active=True
        )
        self.customer = CustomerStampCard.objects.create(
            customer_name="Pooja Shrestha",
            phone_number="9801234567",
            current_stamps=6,
            google_review_verified=True,
            status="active"
        )

    def test_public_stamp_card_view(self):
        response = self.client.get(reverse('stamp_card'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Google Review Bonus")
        self.assertContains(response, "Free Candle Tin")
        self.assertContains(response, "Check Your Live Digital Card")

    def test_customer_phone_lookup_found(self):
        response = self.client.get(reverse('stamp_card'), {'phone': '9801234567'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Namaste, Pooja Shrestha!")
        self.assertContains(response, "6 of 10 stamps")
        self.assertContains(response, "Stamped ✓")

    def test_customer_phone_lookup_not_found(self):
        response = self.client.get(reverse('stamp_card'), {'phone': '9800000000'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Number not registered yet")


class ShowcaseAndHealthTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.settings = SiteSettings.load()
        self.settings.site_name = "Mithila Sutra"
        self.settings.whatsapp_number = "9779707419064"
        self.settings.save()
        self.saree_cat = Category.objects.create(name="Silk Sarees", slug="silk-sarees", is_featured=True)
        self.candle_cat = Category.objects.create(name="Artisanal Candles", slug="artisanal-candles", is_featured=True)
        self.new_saree = Product.objects.create(
            name="Kanchipuram Lotus Saree",
            category=self.saree_cat,
            price=Decimal("12500.00"),
            is_new_arrival=True,
            display_order=1,
            is_active=True
        )
        self.new_candle = Product.objects.create(
            name="3D Sculpted Lotus Candle",
            category=self.candle_cat,
            price=Decimal("1850.00"),
            is_new_arrival=True,
            display_order=2,
            is_active=True
        )

    def test_health_endpoint(self):
        response = self.client.get(reverse('health_check'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'healthy')

    def test_new_arrivals_page_and_ordering(self):
        response = self.client.get(reverse('new_arrivals'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Kanchipuram Lotus Saree")
        self.assertContains(response, "3D Sculpted Lotus Candle")
        self.assertContains(response, "New Arrival")

    def test_gallery_page(self):
        response = self.client.get(reverse('gallery'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "The Atelier Gallery")

    def test_home_no_ecommerce_cart_and_has_hero(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Where Tradition Meets")
        self.assertNotContains(response, "Add to Cart")
        self.assertNotContains(response, "Checkout")

