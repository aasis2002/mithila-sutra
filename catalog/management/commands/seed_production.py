import os
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from catalog.models import SiteSettings, Category, Product, StampReward, CustomerStampCard

class Command(BaseCommand):
    help = "Seeds initial production data (Site settings, categories, milestone rewards, and admin user) on cloud deploy."

    def handle(self, *args, **options):
        self.stdout.write("Checking and seeding initial production data...")

        # 1. Site Settings
        settings = SiteSettings.load()
        settings.site_name = "Mithila Sutra"
        settings.tagline = "Tradition in Elegance, Light in Every Moment"
        settings.hero_badge = "🇳🇵 Biratnagar-01, Morang & Nationwide Nepal"
        settings.hero_title = "Artisanal Craftsmanship, Designed for Modern Living"
        settings.hero_subtitle = "Curated Mithila silk weaves, bespoke draping, and hand-poured botanical soy candles. Discover luxury made personal."
        settings.address = "Namuna Marg, Biratnagar-01, Morang, Nepal"
        settings.currency_symbol = "रू"
        settings.currency_code = "NPR"
        if not settings.whatsapp_number or settings.whatsapp_number == "15550192834":
            settings.whatsapp_number = os.environ.get('WHATSAPP_NUMBER', '9779800000000')
        settings.save()
        self.stdout.write(self.style.SUCCESS("✓ SiteSettings initialized."))

        # 2. Categories
        saree_cat, _ = Category.objects.get_or_create(
            slug="silk-sarees",
            defaults={
                'name': "Silk Sarees",
                'description': "Heirloom handcrafted Mithila silk drapes and bespoke bridal sarees.",
                'is_featured': True,
                'order': 1,
            }
        )
        candle_cat, _ = Category.objects.get_or_create(
            slug="artisanal-candles",
            defaults={
                'name': "Artisanal Candles",
                'description': "Eco-friendly botanical soy wax aroma candles hand-poured in small batches.",
                'is_featured': True,
                'order': 2,
            }
        )
        self.stdout.write(self.style.SUCCESS("✓ Categories verified."))

        # 3. 10 Milestone Rewards
        DEFAULT_REWARDS = [
            {
                'stamp_number': 1,
                'title': 'Google Review',
                'subtitle': 'Instant Bonus',
                'icon': '⭐',
                'is_milestone_reward': True,
                'badge_text': 'Instant Bonus',
                'reward_description': 'Leave a 5-Star Google Review today & unlock your 1st stamp + instant रू 500 voucher on any silk saree or candle order.',
                'reward_value_npr': 'रू 500 Voucher',
                'order': 1,
                'is_active': True,
            },
            {
                'stamp_number': 2,
                'title': '1st Curation',
                'subtitle': 'Saree / Candle',
                'icon': '🪔',
                'is_milestone_reward': False,
                'badge_text': '',
                'reward_description': 'First silk saree drape or soy wax candle curation dispatched from our Biratnagar atelier.',
                'reward_value_npr': '',
                'order': 2,
                'is_active': True,
            },
            {
                'stamp_number': 3,
                'title': 'Soy Candle',
                'subtitle': 'Botanical Blend',
                'icon': '🕯️',
                'is_milestone_reward': False,
                'badge_text': '',
                'reward_description': 'Handcrafted botanical candle blend (Mithila Jasmine, Cedarwood, or Temple Amber).',
                'reward_value_npr': '',
                'order': 3,
                'is_active': True,
            },
            {
                'stamp_number': 4,
                'title': 'Silk Saree',
                'subtitle': 'Mithila Weave',
                'icon': '🥻',
                'is_milestone_reward': False,
                'badge_text': '',
                'reward_description': 'Authentic Mithila silk weave heritage drape chosen from our active collections.',
                'reward_value_npr': '',
                'order': 4,
                'is_active': True,
            },
            {
                'stamp_number': 5,
                'title': 'Free Candle Tin',
                'subtitle': 'रू 1,850 Gift',
                'icon': '🎁',
                'is_milestone_reward': True,
                'badge_text': 'Reward',
                'reward_description': 'Complimentary 50-hour botanical soy wax candle tin dispatched insured with your order.',
                'reward_value_npr': 'रू 1,850 Gift',
                'order': 5,
                'is_active': True,
            },
            {
                'stamp_number': 6,
                'title': 'Festive Drop',
                'subtitle': 'Seasonal Edition',
                'icon': '✨',
                'is_milestone_reward': False,
                'badge_text': '',
                'reward_description': 'Early VIP access to limited seasonal festive saree releases and celebration candle blends.',
                'reward_value_npr': '',
                'order': 6,
                'is_active': True,
            },
            {
                'stamp_number': 7,
                'title': 'Bridal Drape',
                'subtitle': 'Custom Styling',
                'icon': '🌸',
                'is_milestone_reward': False,
                'badge_text': '',
                'reward_description': 'Personalized drape consultation, bespoke blouse matching, and custom aroma pairing.',
                'reward_value_npr': '',
                'order': 7,
                'is_active': True,
            },
            {
                'stamp_number': 8,
                'title': 'Fragrance Set',
                'subtitle': 'Cedar / Saffron',
                'icon': '🕯️',
                'is_milestone_reward': False,
                'badge_text': '',
                'reward_description': 'Artisanal votive duo candle selection with luxury brass tin accents.',
                'reward_value_npr': '',
                'order': 8,
                'is_active': True,
            },
            {
                'stamp_number': 9,
                'title': 'VIP Status',
                'subtitle': 'Priority Atelier',
                'icon': '👑',
                'is_milestone_reward': False,
                'badge_text': '',
                'reward_description': 'Direct concierge priority queue, express dispatch across Nepal, and customized packaging.',
                'reward_value_npr': '',
                'order': 9,
                'is_active': True,
            },
            {
                'stamp_number': 10,
                'title': 'Grand Finale',
                'subtitle': '15% Lifetime + Hamper',
                'icon': '🏆',
                'is_milestone_reward': True,
                'badge_text': 'Grand Finale',
                'reward_description': 'Permanent 15% Lifetime VIP discount on all future orders + bespoke Mithila bridal aroma candle gift hamper.',
                'reward_value_npr': '15% Lifetime VIP',
                'order': 10,
                'is_active': True,
            },
        ]
        for r in DEFAULT_REWARDS:
            StampReward.objects.get_or_create(stamp_number=r['stamp_number'], defaults=r)
        self.stdout.write(self.style.SUCCESS("✓ 10 Milestone Rewards verified."))

        # 4. Superuser creation from environment or default
        User = get_user_model()
        admin_username = os.environ.get('DJANGO_SUPERUSER_USERNAME', 'admin')
        admin_email = os.environ.get('DJANGO_SUPERUSER_EMAIL', 'admin@mithilasutra.com')
        admin_password = os.environ.get('DJANGO_SUPERUSER_PASSWORD')

        if admin_password and not User.objects.filter(username=admin_username).exists():
            User.objects.create_superuser(
                username=admin_username,
                email=admin_email,
                password=admin_password
            )
            self.stdout.write(self.style.SUCCESS(f"✓ Created superuser '{admin_username}' from environment."))
        elif not User.objects.filter(is_staff=True).exists():
            User.objects.create_superuser(
                username="admin",
                email="admin@mithilasutra.com",
                password="MithilaSutra2026!"
            )
            self.stdout.write(self.style.WARNING("✓ Created initial admin (Username: admin / Password: MithilaSutra2026!) - Please change password after deploy."))

        self.stdout.write(self.style.SUCCESS("Production seed completed successfully!"))
