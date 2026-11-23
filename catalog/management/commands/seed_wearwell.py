import os
from decimal import Decimal
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils.text import slugify

from catalog.models import Category, Product, ProductImage, SiteSettings, ContactInquiry


def generate_luxury_image(title, subtitle, width=800, height=1000, bg_color="#18181b", text_color="#f8fafc", accent_color="#c5a880"):
    """
    Generate an elegant luxury fashion placeholder image with Pillow.
    """
    img = Image.new("RGB", (width, height), bg_color)
    draw = ImageDraw.Draw(img)

    # Decorative border
    inset = 35
    draw.rectangle([inset, inset, width - inset, height - inset], outline=accent_color, width=2)
    draw.rectangle([inset + 10, inset + 10, width - inset - 10, height - inset - 10], outline=accent_color, width=1)

    # Centered branding symbol
    center_x = width // 2
    center_y = height // 2 - 40

    # Draw luxury monogram icon
    icon_size = 50
    draw.ellipse([center_x - icon_size, center_y - 120 - icon_size, center_x + icon_size, center_y - 120 + icon_size], outline=accent_color, width=3)
    
    # Text drawing
    try:
        # Default fallback bitmap font if TTF isn't installed
        font_large = ImageFont.load_default()
    except Exception:
        font_large = None

    # Title text
    draw.text((center_x, center_y), title.upper(), fill=text_color, anchor="mm")
    # Subtitle text
    draw.text((center_x, center_y + 40), subtitle.upper(), fill=accent_color, anchor="mm")
    draw.text((center_x, center_y + 80), "WEARWELL ATELIER", fill="#94a3b8", anchor="mm")

    # Corner ornaments
    draw.line([inset, inset, inset + 25, inset], fill=accent_color, width=4)
    draw.line([inset, inset, inset, inset + 25], fill=accent_color, width=4)
    draw.line([width - inset, inset, width - inset - 25, inset], fill=accent_color, width=4)
    draw.line([width - inset, inset, width - inset, inset + 25], fill=accent_color, width=4)
    draw.line([inset, height - inset, inset + 25, height - inset], fill=accent_color, width=4)
    draw.line([inset, height - inset, inset, height - inset - 25], fill=accent_color, width=4)
    draw.line([width - inset, height - inset, width - inset - 25, height - inset], fill=accent_color, width=4)
    draw.line([width - inset, height - inset, width - inset, height - inset - 25], fill=accent_color, width=4)

    buf = BytesIO()
    img.save(buf, format="JPEG", quality=90)
    buf.seek(0)
    return buf.read()


class Command(BaseCommand):
    help = "Seeds WearWell with default SiteSettings, admin user, curated categories, and products."

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("Beginning WearWell seed procedure..."))

        # 1. Ensure Superuser
        User = get_user_model()
        admin_user, created = User.objects.get_or_create(username="admin", defaults={
            "email": "admin@wearwell.com",
            "is_staff": True,
            "is_superuser": True,
        })
        if created:
            admin_user.set_password("admin123")
            admin_user.save()
            self.stdout.write(self.style.SUCCESS("Created default admin user: 'admin' (password: 'admin123')"))
        else:
            admin_user.is_staff = True
            admin_user.is_superuser = True
            admin_user.save()
            self.stdout.write(self.style.SUCCESS("Existing admin user updated with staff privileges."))

        # 2. SiteSettings
        settings = SiteSettings.load()
        settings.site_name = "WearWell"
        settings.tagline = "Artisan Sartorial Elegance & Luxury Fashion"
        settings.whatsapp_number = "15550192834"
        settings.whatsapp_default_message = "Hello WearWell Concierge, I would like to inquire about your collection."
        settings.email = "concierge@wearwell.com"
        settings.phone = "+1 (555) 019-2834"
        settings.address = "450 Fashion Avenue, 12th Floor, New York, NY 10018"
        settings.business_hours = "Monday – Saturday: 9:00 AM – 7:00 PM EST"
        settings.currency_symbol = "$"
        settings.currency_code = "USD"
        settings.hero_badge = "Spring / Summer 2026 Lookbook"
        settings.hero_title = "Artisanal Craftsmanship, Designed for Modern Living"
        settings.hero_subtitle = "Curated wardrobe staples, bespoke tailoring, and sustainably crafted pieces. Discover luxury made personal."
        settings.about_story = (
            "Founded with a passion for intentional style, WearWell curates heirloom-quality fashion items. "
            "Every silhouette is designed to seamlessly blend comfort, prestige, and timeless durability. "
            "We reject fast-fashion compromises in favor of slow, deliberate sartorial mastery."
        )
        settings.about_mission = (
            "We produce in numbered batches to eliminate excess waste. Every client works directly with our "
            "styling concierge to ensure exact proportions, natural fabric drapes, and long-lasting satisfaction."
        )
        settings.instagram_url = "https://instagram.com"
        settings.facebook_url = "https://facebook.com"
        settings.tiktok_url = "https://tiktok.com"
        settings.pinterest_url = "https://pinterest.com"
        settings.save()
        self.stdout.write(self.style.SUCCESS("SiteSettings configured."))

        # 3. Categories
        categories_data = [
            {
                "name": "Men's Tailoring",
                "slug": "mens-tailoring",
                "description": "Bespoke suiting, structured overcoats, and refined Italian wool trousers tailored for effortless distinction.",
                "is_featured": True,
                "order": 1,
                "bg_color": "#1e293b",
            },
            {
                "name": "Women's Couture",
                "slug": "womens-couture",
                "description": "Graceful silhouettes, pure Mulberry silk evening gowns, and double-breasted trench coats of peerless quality.",
                "is_featured": True,
                "order": 2,
                "bg_color": "#27272a",
            },
            {
                "name": "Fine Knitwear",
                "slug": "fine-knitwear",
                "description": "Ultra-soft Scottish and Mongolian cashmere sweaters, rib-knit cardigans, and lightweight transitional layers.",
                "is_featured": True,
                "order": 3,
                "bg_color": "#1c1917",
            },
            {
                "name": "Artisanal Leather",
                "slug": "artisanal-leather",
                "description": "Hand-burnished Tuscan calfskin weekender bags, blake-stitched footwear, and vegetable-tanned belts.",
                "is_featured": True,
                "order": 4,
                "bg_color": "#292524",
            },
            {
                "name": "Timeless Accessories",
                "slug": "timeless-accessories",
                "description": "Hand-rolled silk foulards, hand-carved eyewear, and heirloom cashmere blankets for refined living.",
                "is_featured": True,
                "order": 5,
                "bg_color": "#0f172a",
            },
        ]

        categories_map = {}
        for cat_info in categories_data:
            cat, created = Category.objects.get_or_create(slug=cat_info["slug"], defaults={
                "name": cat_info["name"],
                "description": cat_info["description"],
                "is_featured": cat_info["is_featured"],
                "order": cat_info["order"],
            })
            if not cat.image:
                img_bytes = generate_luxury_image(
                    title=cat_info["name"],
                    subtitle="COLLECTION",
                    width=800,
                    height=600,
                    bg_color=cat_info["bg_color"]
                )
                cat.image.save(f"{cat_info['slug']}.jpg", ContentFile(img_bytes), save=True)
            categories_map[cat_info["slug"]] = cat
            self.stdout.write(self.style.SUCCESS(f"Category '{cat.name}' verified."))

        # 4. Products Data
        products_data = [
            # Men's Tailoring
            {
                "category_slug": "mens-tailoring",
                "name": "Napoli Double-Breasted Wool Blazer",
                "slug": "napoli-double-breasted-wool-blazer",
                "sku": "WW-TAIL-01",
                "short_description": "Crafted from double-faced 120s virgin wool with horn buttons and canvassed lapels.",
                "description": (
                    "The Napoli Double-Breasted Blazer epitomizes unstructured Southern Italian elegance. "
                    "Constructed with a soft shoulder line and natural floating canvas, it drapes impeccably over "
                    "both lightweight knits and crisp poplin shirts. Finished with hand-sewn buttonholes and genuine horn buttons."
                ),
                "price": Decimal("680.00"),
                "original_price": Decimal("850.00"),
                "stock_status": "in_stock",
                "is_featured": True,
                "specifications": {
                    "Fabric": "100% Super 120s Virgin Wool",
                    "Weave": "Hopsack Breathable",
                    "Fit": "Neapolitan Soft Tailored",
                    "Origin": "Biella & Naples, Italy",
                    "Care": "Specialist Dry Clean Only"
                },
                "bg": "#1e293b",
            },
            {
                "category_slug": "mens-tailoring",
                "name": "Florence Pleated Flannel Trousers",
                "slug": "florence-pleated-flannel-trousers",
                "sku": "WW-TAIL-02",
                "short_description": "Single forward pleats with side adjusters and a flattering mid-to-high rise.",
                "description": (
                    "Woven by historic mills in Tuscany, these wool flannel trousers feature a generous cuff and classic side adjusters, "
                    "eliminating the need for a belt while creating clean visual verticality."
                ),
                "price": Decimal("295.00"),
                "original_price": Decimal("350.00"),
                "stock_status": "in_stock",
                "is_featured": False,
                "specifications": {
                    "Material": "100% Wool Flannel (340g)",
                    "Waistband": "Extended Tab with Brass Side Adjusters",
                    "Leg Opening": "19cm Cuffed Finish",
                    "Origin": "Florence, Italy"
                },
                "bg": "#334155",
            },
            {
                "category_slug": "mens-tailoring",
                "name": "Milanese Silk-Blend Evening Tuxedo",
                "slug": "milanese-silk-blend-evening-tuxedo",
                "sku": "WW-TAIL-03",
                "short_description": "Midnight navy two-piece tuxedo with grosgrain silk peak lapels.",
                "description": (
                    "For formal gala appearances and black-tie celebrations. Handcrafted with an interior silk lining "
                    "and matched grosgrain piping along the trouser outseam."
                ),
                "price": Decimal("1250.00"),
                "original_price": None,
                "stock_status": "limited",
                "is_featured": True,
                "specifications": {
                    "Composition": "85% Wool, 15% Mulberry Silk",
                    "Lapel": "Grosgrain Silk Peak",
                    "Cut": "Tailored European Slim",
                    "Origin": "Milan, Italy"
                },
                "bg": "#020617",
            },

            # Women's Couture
            {
                "category_slug": "womens-couture",
                "name": "Sienna Bias-Cut Silk Evening Gown",
                "slug": "sienna-bias-cut-silk-evening-gown",
                "sku": "WW-COUT-01",
                "short_description": "Pure 22 momme silk charmeuse that skims the silhouette with effortless movement.",
                "description": (
                    "Engineered on the true bias for a liquid-like drape that contours naturally without constricting. "
                    "Features a cowl neckline and an open low back finished with delicate rouleau ties."
                ),
                "price": Decimal("890.00"),
                "original_price": Decimal("1100.00"),
                "stock_status": "in_stock",
                "is_featured": True,
                "specifications": {
                    "Fabric": "100% Grade 6A Mulberry Silk Charmeuse",
                    "Weight": "22 Momme Heavy Drape",
                    "Details": "Hand-rolled French Seams",
                    "Care": "Dry Clean or Hand Wash Cold"
                },
                "bg": "#450a0a",
            },
            {
                "category_slug": "womens-couture",
                "name": "Monaco Structured Trench Coat",
                "slug": "monaco-structured-trench-coat",
                "sku": "WW-COUT-02",
                "short_description": "Water-repellent gabardine with leather storm flaps and horn buckle belt.",
                "description": (
                    "An architectural reimagining of the timeless trench coat. Features raglan sleeves, storm flaps, and "
                    "a removable quilted thermal lining for versatile four-season elegance."
                ),
                "price": Decimal("740.00"),
                "original_price": None,
                "stock_status": "in_stock",
                "is_featured": True,
                "specifications": {
                    "Outer": "100% Cotton Gabardine Water-Repellent",
                    "Lining": "Viscose Twill",
                    "Hardware": "Hand-Finished Horn Buckles",
                    "Length": "118 cm Below Knee"
                },
                "bg": "#27272a",
            },
            {
                "category_slug": "womens-couture",
                "name": "Verona Draped Cashmere Wrap Dress",
                "slug": "verona-draped-cashmere-wrap-dress",
                "sku": "WW-COUT-03",
                "short_description": "Sumptuous two-ply cashmere knitted into a midi wrap silhouette with self-tie belt.",
                "description": (
                    "The ultimate fusion of loungewear softness and evening glamour. Knitted with fine Mongolian yarn "
                    "that resists pilling and maintains its shape through years of wear."
                ),
                "price": Decimal("560.00"),
                "original_price": Decimal("620.00"),
                "stock_status": "limited",
                "is_featured": False,
                "specifications": {
                    "Composition": "100% Mongolian Cashmere (12 Gauge)",
                    "Silhouette": "Midi A-Line Wrap",
                    "Origin": "Inner Mongolia"
                },
                "bg": "#3f3f46",
            },

            # Fine Knitwear
            {
                "category_slug": "fine-knitwear",
                "name": "Scottish Cashmere Rollneck Sweater",
                "slug": "scottish-cashmere-rollneck-sweater",
                "sku": "WW-KNIT-01",
                "short_description": "Four-ply Todd & Duncan cashmere spun using pure Scottish mountain water.",
                "description": (
                    "Dense, velvety, and substantial. The high rollneck collar holds its shape without pinching, "
                    "offering reliable warmth on chilly coastal mornings and autumn strolls."
                ),
                "price": Decimal("420.00"),
                "original_price": None,
                "stock_status": "in_stock",
                "is_featured": True,
                "specifications": {
                    "Yarn": "4-Ply Todd & Duncan Cashmere",
                    "Collar": "Ribbed Fold-Over Turtleneck",
                    "Gauge": "7 Gauge Heavyweight",
                    "Origin": "Hawick, Scotland"
                },
                "bg": "#1c1917",
            },
            {
                "category_slug": "fine-knitwear",
                "name": "Merino Ribbed Zip Cardigan",
                "slug": "merino-ribbed-zip-cardigan",
                "sku": "WW-KNIT-02",
                "short_description": "Full-cardigan stitch in extra-fine Australian merino wool with two-way Swiss zipper.",
                "description": (
                    "A versatile mid-layer engineered with Riri two-way metal zippers. Stands up to travel, layering, "
                    "and active lifestyles with resilient elasticity."
                ),
                "price": Decimal("340.00"),
                "original_price": Decimal("395.00"),
                "stock_status": "in_stock",
                "is_featured": False,
                "specifications": {
                    "Material": "100% Extra-Fine Merino (19.5 Micron)",
                    "Closure": "Dual Riri Swiss Metal Zipper",
                    "Finish": "Enzyme Washed Anti-Shrink"
                },
                "bg": "#44403c",
            },

            # Artisanal Leather
            {
                "category_slug": "artisanal-leather",
                "name": "Tuscan Vegetable-Tanned Weekender",
                "slug": "tuscan-vegetable-tanned-weekender",
                "sku": "WW-LTHR-01",
                "short_description": "Hand-stitched full-grain Vachetta leather with solid brass hardware.",
                "description": (
                    "Cut by hand in Santa Croce sull'Arno. The untreated vegetable-tanned leather develops an enviable "
                    "golden-amber patina with each voyage you take. Includes reinforced bottom studs and padded strap."
                ),
                "price": Decimal("950.00"),
                "original_price": Decimal("1200.00"),
                "stock_status": "limited",
                "is_featured": True,
                "specifications": {
                    "Leather": "Full-Grain Italian Vachetta (2.2mm)",
                    "Hardware": "Cast Solid Brass with Antiqued Polish",
                    "Dimensions": "52 x 30 x 26 cm (Carry-On Approved)",
                    "Origin": "Florence, Italy"
                },
                "bg": "#292524",
            },
            {
                "category_slug": "artisanal-leather",
                "name": "Hand-Burnished Oxford Dress Shoes",
                "slug": "hand-burnished-oxford-dress-shoes",
                "sku": "WW-LTHR-02",
                "short_description": "Goodyear-welted cap-toe oxfords in French boxcalf with channeled oak-bark soles.",
                "description": (
                    "Built on our proprietary last designed over 18 months for all-day comfort. Each pair undergoes "
                    "four hours of manual hand-glazing and burnishing to create depth and luster."
                ),
                "price": Decimal("480.00"),
                "original_price": None,
                "stock_status": "in_stock",
                "is_featured": False,
                "specifications": {
                    "Upper": "French Boxcalf Leather (Tannerie d'Annonay)",
                    "Construction": "Goodyear Welted with Beveled Waist",
                    "Sole": "J. Rendenbach Oak-Bark Tanned Leather",
                    "Origin": "Northamptonshire, England"
                },
                "bg": "#1f1d1d",
            },

            # Timeless Accessories
            {
                "category_slug": "timeless-accessories",
                "name": "Como Hand-Rolled Mulberry Silk Scarf",
                "slug": "como-hand-rolled-mulberry-silk-scarf",
                "sku": "WW-ACC-01",
                "short_description": "Archival geometric pattern screen-printed on Lake Como silk twill.",
                "description": (
                    "Finished with hand-rolled hems that curl neatly toward the printed face. Adds instant Parisian "
                    "chic to an overcoat or lightweight blazer."
                ),
                "price": Decimal("195.00"),
                "original_price": None,
                "stock_status": "in_stock",
                "is_featured": False,
                "specifications": {
                    "Material": "100% Silk Twill (18 Momme)",
                    "Size": "90 x 90 cm Square",
                    "Hem": "Hand-Rolled and Hand-Stitched",
                    "Origin": "Lake Como, Italy"
                },
                "bg": "#0f172a",
            },
            {
                "category_slug": "timeless-accessories",
                "name": "Tortoiseshell Japanese Acetate Sunglasses",
                "slug": "tortoiseshell-japanese-acetate-sunglasses",
                "sku": "WW-ACC-02",
                "short_description": "Hand-polished Takiron cellulose acetate with Carl Zeiss mineral glass lenses.",
                "description": (
                    "Features seven-barrel hinges and custom wire core filigree. Offers 100% UV400 protection with "
                    "anti-reflective rear coatings."
                ),
                "price": Decimal("280.00"),
                "original_price": Decimal("320.00"),
                "stock_status": "in_stock",
                "is_featured": True,
                "specifications": {
                    "Frame": "Japanese Cotton-Based Cellulose Acetate (8mm)",
                    "Lenses": "Carl Zeiss Polarized Green G-15",
                    "Hinges": "7-Barrel Custom Riveted",
                    "Origin": "Sabae, Fukui, Japan"
                },
                "bg": "#1e1b4b",
            },
        ]

        for p_data in products_data:
            cat = categories_map.get(p_data["category_slug"])
            product, p_created = Product.objects.get_or_create(slug=p_data["slug"], defaults={
                "name": p_data["name"],
                "category": cat,
                "sku": p_data["sku"],
                "short_description": p_data["short_description"],
                "description": p_data["description"],
                "price": p_data["price"],
                "original_price": p_data["original_price"],
                "stock_status": p_data["stock_status"],
                "is_featured": p_data["is_featured"],
                "is_active": True,
                "specifications": p_data["specifications"],
            })

            # Check if product already has images
            if not product.images.exists():
                # Primary image
                img1_bytes = generate_luxury_image(
                    title=product.name[:24],
                    subtitle=cat.name if cat else "PIECE",
                    width=800,
                    height=1000,
                    bg_color=p_data.get("bg", "#18181b"),
                    accent_color="#c5a880"
                )
                pi1 = ProductImage(product=product, is_primary=True, order=0, alt_text=f"{product.name} Front View")
                pi1.image.save(f"{product.slug}-front.jpg", ContentFile(img1_bytes), save=True)

                # Secondary detail image
                img2_bytes = generate_luxury_image(
                    title="FABRIC DETAIL",
                    subtitle="CLOSEUP",
                    width=800,
                    height=1000,
                    bg_color="#27272a",
                    accent_color="#e2e8f0"
                )
                pi2 = ProductImage(product=product, is_primary=False, order=1, alt_text=f"{product.name} Fabric Detail")
                pi2.image.save(f"{product.slug}-detail.jpg", ContentFile(img2_bytes), save=True)

            self.stdout.write(self.style.SUCCESS(f"Product '{product.name}' seeded."))

        # 5. Sample Contact Inquiry
        if not ContactInquiry.objects.exists():
            ContactInquiry.objects.create(
                name="Lord Julian Sterling",
                email="julian.sterling@mayfair.co.uk",
                phone="+44 7911 123456",
                subject="Bespoke Sizing for Napoli Double-Breasted Blazer",
                message="Good afternoon. I am inquiring whether the Napoli Blazer can be tailored with 2cm additional sleeve length and working surgeon cuffs. Looking forward to your advice.",
                product=Product.objects.filter(slug="napoli-double-breasted-wool-blazer").first(),
                is_read=False
            )
            self.stdout.write(self.style.SUCCESS("Sample customer inquiry seeded."))

        self.stdout.write(self.style.SUCCESS("\nWearWell database seeding completed successfully!"))
        self.stdout.write(self.style.NOTICE("Admin credentials: user: 'admin', pass: 'admin123'"))

