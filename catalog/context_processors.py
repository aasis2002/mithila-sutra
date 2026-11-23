from .models import SiteSettings, Category, Product

def site_settings(request):
    """
    Minimal read-only context processor providing UI helpers, brand settings,
    and localization data for the Nepali e-commerce market.
    Does not modify database records or alter existing query logic.
    """
    settings = SiteSettings.load()
    nav_categories = Category.objects.all().order_by('order', 'name')
    featured_categories = Category.objects.filter(is_featured=True).order_by('order')[:6]
    
    clean_whatsapp = settings.clean_whatsapp_number()
    whatsapp_general_url = f"https://wa.me/{clean_whatsapp}?text={settings.whatsapp_default_message.replace(' ', '%20')}"
    
    # Nepali market UI helpers (read-only)
    nepal_market = {
        'currency_symbol': 'रू',
        'currency_code': 'NPR',
        'country_name': 'Nepal',
        'country_code': 'NP',
        'valley_delivery_time': '1–2 Days (Biratnagar & Morang)',
        'local_delivery_time': '1–2 Days (Biratnagar, Morang, Sunsari)',
        'outside_valley_delivery_time': '2–4 Days (Nationwide Courier Across Nepal)',
        'brand_motto': 'Tradition in Elegance, Light in Every Moment',
        'brand_pillars': [
            {'title': 'Premium Quality', 'subtitle': 'Zari silks & pure cotton wicks', 'icon': 'diamond'},
            {'title': 'Handcrafted with Love', 'subtitle': 'Artisanal Mithila craftsmanship', 'icon': 'heart'},
            {'title': 'Eco-Friendly', 'subtitle': 'Pure soy wax & sustainable silks', 'icon': 'leaf'},
            {'title': 'Perfect for Every Occasion', 'subtitle': 'Festivals, weddings & sacred rituals', 'icon': 'gift'},
        ],
        'payment_methods': [
            {'name': 'Cash on Delivery (COD)', 'icon': 'cod', 'desc': 'Pay cash at doorstep'},
            {'name': 'eSewa Mobile Wallet', 'icon': 'esewa', 'desc': 'Instant digital transfer'},
            {'name': 'Khalti Digital Wallet', 'icon': 'khalti', 'desc': 'Fast QR / wallet payment'},
            {'name': 'Fonepay / Mobile Banking', 'icon': 'fonepay', 'desc': 'Direct bank QR scan'},
        ],
        'phone_prefix': '+977',
        'support_hours': '10:00 AM – 7:00 PM NPT',
        'free_shipping_threshold': 5000,  # NPR 5,000
    }
    
    return {
        'site_settings': settings,
        'nav_categories': nav_categories,
        'featured_categories': featured_categories,
        'whatsapp_general_url': whatsapp_general_url,
        'nepal_market': nepal_market,
        'banner_url': '/static/images/mithila_sutra_banner.jpg',
        'logo_url': settings.logo.url if settings.logo else '/static/images/mithila_sutra_logo.jpg',
    }
