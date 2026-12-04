import os
import urllib.parse
from io import BytesIO
from PIL import Image

from django.core.files.base import ContentFile
from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class SiteSettings(models.Model):
    """
    Singleton model for storing store contact, social, brand, and WhatsApp settings.
    """
    site_name = models.CharField(max_length=100, default="WearWell")
    tagline = models.CharField(
        max_length=255,
        default="Timeless Sartorial Elegance & Luxury Fashion"
    )
    logo = models.ImageField(upload_to='site/', blank=True, null=True)
    favicon = models.ImageField(upload_to='site/', blank=True, null=True)
    
    # WhatsApp configuration
    whatsapp_number = models.CharField(
        max_length=25,
        default="15550192834",
        help_text="Country code + phone without '+' or dashes (e.g. 15550192834 for US or 447123456789 for UK)"
    )
    whatsapp_default_message = models.TextField(
        default="Hello WearWell Concierge, I am interested in inquiring about your collection.",
        help_text="Default greeting used for general store inquiries"
    )
    
    # Store contact info
    email = models.EmailField(default="concierge@wearwell.com")
    phone = models.CharField(max_length=40, default="+977 980-0000000")
    address = models.TextField(default="Namuna Marg, Biratnagar-01, Morang, Nepal")
    google_maps_url = models.URLField(
        blank=True,
        default="",
        help_text="Direct Google Business Profile / Google Maps link for Atelier Studio & Location"
    )
    business_hours = models.CharField(max_length=150, default="Mon - Sat: 10:00 AM - 7:00 PM NPT")
    
    # Currency
    currency_symbol = models.CharField(max_length=10, default="$")
    currency_code = models.CharField(max_length=10, default="USD")
    
    # Social links
    instagram_url = models.URLField(blank=True, default="https://instagram.com")
    facebook_url = models.URLField(blank=True, default="https://facebook.com")
    tiktok_url = models.URLField(blank=True, default="https://tiktok.com")
    pinterest_url = models.URLField(blank=True, default="https://pinterest.com")
    
    # Hero section content (Admin-configurable for homepage showcase)
    hero_badge = models.CharField(
        max_length=80,
        default="🇳🇵 Biratnagar-01, Morang & Nationwide Nepal",
        blank=True,
        help_text="Location / collection pill badge shown above the main homepage headline"
    )
    hero_title = models.CharField(
        max_length=255,
        default="Artisanal Craftsmanship, Designed for Modern Living",
        help_text="Main homepage headline"
    )
    hero_subtitle = models.TextField(
        default="Curated wardrobe staples, bespoke tailoring, and sustainably crafted pieces. Discover luxury made personal.",
        help_text="Introductory narrative displayed beneath the main headline"
    )
    
    # About page content
    about_story = models.TextField(
        default="Founded with a passion for intentional style, WearWell curates heirloom-quality fashion items. Every silhouette is designed to seamlessly blend comfort, prestige, and timeless durability.",
        blank=True
    )
    about_mission = models.TextField(
        default="We reject fast-fashion waste in favor of sustainable fabrics, ethically conscious ateliers, and direct personal customer care.",
        blank=True
    )

    # Stamp Program Marketing Settings
    stamp_program_active = models.BooleanField(
        default=True,
        help_text="Activate or deactivate the Privilege Stamp Card program"
    )
    stamp_program_title = models.CharField(
        max_length=150,
        default="MITHILA SUTRA PRIVILEGE STAMP CARD",
        help_text="Headline for the digital stamp card program"
    )
    stamp_program_subtitle = models.TextField(
        default="Every Purchase Brings You Closer to Something Special.",
        help_text="Program tagline on the stamp card page"
    )
    stamp_qualifying_rules = models.TextField(
        default="Collect 1 stamp per qualifying handcrafted saree or 3D candle purchase. Complete all 5 stamps to unlock your exclusive physical reward.",
        blank=True,
        help_text="Configurable qualifying purchase or activity rules"
    )
    stamp_instant_bonus_text = models.CharField(
        max_length=255,
        default="Every Purchase Brings You Closer to Something Special.",
        blank=True,
        help_text="Optional secondary program highlight text"
    )
    stamp_google_review_url = models.URLField(
        blank=True,
        default="",
        help_text="Optional voluntary feedback / Google Review invitation link (not tied to rewards)"
    )

    class Meta:
        verbose_name = "Site Settings"
        verbose_name_plural = "Site Settings"

    def __str__(self):
        return f"{self.site_name} Settings"

    def save(self, *args, **kwargs):
        # Enforce singleton
        self.pk = 1
        if kwargs.get('force_insert', False) and SiteSettings.objects.filter(pk=1).exists():
            kwargs.pop('force_insert', None)
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def clean_whatsapp_number(self):
        """Sanitize phone number to keep only digits, falling back to WHATSAPP_NUMBER env var if blank."""
        raw = self.whatsapp_number or ""
        if not raw and os.environ.get("WHATSAPP_NUMBER"):
            raw = os.environ.get("WHATSAPP_NUMBER", "")
        return "".join(c for c in raw if c.isdigit())


class Category(models.Model):
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=150, unique=True, blank=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='categories/', blank=True, null=True)
    is_featured = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Category"
        verbose_name_plural = "Categories"
        ordering = ['order', 'name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1
            while Category.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('category_detail', kwargs={'slug': self.slug})

    @property
    def product_count(self):
        return self.products.filter(is_active=True).count()


class Product(models.Model):
    STOCK_STATUS_CHOICES = [
        ('in_stock', 'In Stock'),
        ('limited', 'Limited Stock'),
        ('pre_order', 'Available for Pre-Order'),
        ('made_to_order', 'Made to Order'),
        ('out_of_stock', 'Currently Sold Out'),
    ]

    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=280, unique=True, blank=True)
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='products'
    )
    sku = models.CharField(max_length=60, blank=True, null=True, help_text="Stock Keeping Unit / Reference ID")
    short_description = models.CharField(max_length=350, blank=True, help_text="Brief tagline shown on product cards")
    description = models.TextField(help_text="Detailed rich description, styling advice, and materials")
    
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text="Leave blank if price is on request")
    original_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Optional previous/MSRP price to show discount"
    )
    
    stock_status = models.CharField(
        max_length=30,
        choices=STOCK_STATUS_CHOICES,
        default='in_stock'
    )
    is_featured = models.BooleanField(default=False, help_text="Highlight on homepage showcase")
    is_new_arrival = models.BooleanField(default=False, help_text="Highlight in New Arrivals showcase")
    display_order = models.PositiveIntegerField(default=0, help_text="Controls display order (lower numbers appear first)")
    is_active = models.BooleanField(default=True, help_text="Control public visibility")
    
    # Specifications stored as JSON dictionary (e.g. Material, Origin, Fit, Care)
    specifications = models.JSONField(
        default=dict,
        blank=True,
        help_text="Product details key-values, e.g. {'Material': '100% Merino Wool', 'Fit': 'Tailored', 'Origin': 'Italy'}"
    )
    views_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Product"
        verbose_name_plural = "Products"
        ordering = ['display_order', '-is_featured', '-created_at']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1
            while Product.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('product_detail', kwargs={'slug': self.slug})

    @property
    def primary_image(self):
        primary = self.images.filter(is_primary=True).first()
        if primary:
            return primary
        return self.images.first()

    @property
    def discount_percent(self):
        if self.price and self.original_price and self.original_price > self.price:
            diff = self.original_price - self.price
            return int(round((diff / self.original_price) * 100))
        return 0

    def get_whatsapp_url(self, request=None):
        """
        Builds the WhatsApp click-to-chat URL with pre-filled product details.
        """
        settings = SiteSettings.load()
        phone = settings.clean_whatsapp_number()

        if request:
            product_url = request.build_absolute_uri(self.get_absolute_url())
        else:
            product_url = self.get_absolute_url()

        currency = settings.currency_symbol
        price_str = f"{currency}{self.price:,.2f}" if self.price is not None else "Price on Request"
        sku_info = f" [SKU: {self.sku}]" if self.sku else ""

        message = (
            f"Hello {settings.site_name}! I am interested in {self.name}{sku_info} ({price_str}). "
            f"Please share more details, availability and pricing.\n\n"
            f"View piece: {product_url}"
        )

        encoded_message = urllib.parse.quote(message)
        return f"https://wa.me/{phone}?text={encoded_message}"


def product_image_upload_path(instance, filename):
    return f"products/{instance.product_id or 'temp'}/{filename}"


class ProductImage(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='images'
    )
    image = models.ImageField(upload_to=product_image_upload_path)
    alt_text = models.CharField(max_length=255, blank=True)
    is_primary = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Product Image"
        verbose_name_plural = "Product Images"
        ordering = ['-is_primary', 'order', 'id']

    def __str__(self):
        return f"Image for {self.product.name}"

    def save(self, *args, **kwargs):
        # Auto-set alt_text if blank
        if not self.alt_text and self.product_id:
            self.alt_text = f"{self.product.name} showcase image"

        # If marked as primary, ensure other images for this product are not primary
        if self.is_primary and self.product_id:
            ProductImage.objects.filter(product=self.product).exclude(pk=self.pk).update(is_primary=False)

        # Image optimization / resizing
        if self.image and hasattr(self.image, 'file'):
            try:
                img = Image.open(self.image)
                # Convert RGBA to RGB for JPEG compatibility if needed
                if img.mode in ('RGBA', 'LA', 'P'):
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    if img.mode == 'P':
                        img = img.convert('RGBA')
                    background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                    img = background
                
                # Resize if excessively large
                max_dim = 1600
                if img.width > max_dim or img.height > max_dim:
                    img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
                
                output = BytesIO()
                img.save(output, format='JPEG', quality=88, optimize=True)
                output.seek(0)
                
                base_name = os.path.splitext(self.image.name)[0]
                self.image = ContentFile(output.read(), name=f"{base_name}.jpg")
            except Exception:
                pass

        super().save(*args, **kwargs)


class ContactInquiry(models.Model):
    name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=40, blank=True)
    subject = models.CharField(max_length=200, default="General Catalog Inquiry")
    message = models.TextField()
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='inquiries'
    )
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Contact Inquiry"
        verbose_name_plural = "Contact Inquiries"
        ordering = ['-created_at']

    def __str__(self):
        return f"Inquiry from {self.name} - {self.subject}"


class StampReward(models.Model):
    """
    Milestone rewards for the Privilege Stamp Card.
    Allows administrators to configure and edit every milestone (1 to 10 or more),
    including title, subtitle, icon emoji, prize description, and value in NPR.
    """
    stamp_number = models.PositiveSmallIntegerField(
        unique=True,
        help_text="Milestone stamp number (e.g. 1 to 10)"
    )
    title = models.CharField(
        max_length=100,
        help_text="Milestone title, e.g. 'First Stamp', 'Grand Reward Unlocked!'"
    )
    subtitle = models.CharField(
        max_length=150,
        help_text="Short subtitle, e.g. 'Your Mithila Sutra journey begins.'"
    )
    icon = models.CharField(
        max_length=20,
        default="⭐",
        help_text="Icon or emoji symbol (e.g. ⭐, 🎁, ✨, 🏆, 👑)"
    )
    is_milestone_reward = models.BooleanField(
        default=False,
        help_text="Check if this milestone unlocks the physical reward (Stamp 5 only)"
    )
    badge_text = models.CharField(
        max_length=50,
        blank=True,
        help_text="Optional ribbon badge, e.g. 'Grand Reward'"
    )
    reward_description = models.TextField(
        blank=True,
        help_text="Detailed description of what the customer receives"
    )
    reward_value_npr = models.CharField(
        max_length=60,
        blank=True,
        help_text="Physical reward value (e.g. 'Handcrafted 3D Candle Gift Set')"
    )
    expiry_days = models.PositiveSmallIntegerField(
        default=0,
        help_text="Days after Stamp 5 unlock before reward expires (0 = no expiry)"
    )
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Stamp Milestone & Reward"
        verbose_name_plural = "Stamp Milestones & Rewards"
        ordering = ['stamp_number', 'order']

    def __str__(self):
        return f"Stamp {self.stamp_number}: {self.title} ({self.reward_value_npr or self.subtitle})"


class CustomerStampCard(models.Model):
    """
    Individual 5-Stamp Privilege Card for a Mithila Sutra patron.
    Tracked by registered phone/WhatsApp number and unique Member ID.
    """
    STATUS_CHOICES = [
        ('active', 'Active Patron'),
        ('completed', 'Grand Reward Unlocked (5/5)'),
        ('redeemed', 'Reward Redeemed'),
        ('vip', 'Lifetime VIP Patron'),
        ('paused', 'Paused / Inactive'),
    ]

    card_number = models.CharField(
        max_length=50,
        unique=True,
        blank=True,
        help_text="Unique Member ID (auto-generated e.g. MS-9801234567)"
    )
    customer_name = models.CharField(max_length=120, help_text="Customer's full name")
    phone_number = models.CharField(
        max_length=30,
        db_index=True,
        help_text="Customer phone or WhatsApp number (e.g. 9801234567)"
    )
    email = models.EmailField(blank=True, null=True)
    current_stamps = models.PositiveSmallIntegerField(
        default=1,
        help_text="Stamps collected on current 5-stamp card (0 to 5)"
    )
    total_stamps_accumulated = models.PositiveIntegerField(
        default=1,
        help_text="Total lifetime stamps earned across all cycles"
    )
    cards_completed = models.PositiveSmallIntegerField(
        default=0,
        help_text="Number of completed 5-stamp cycles"
    )
    google_review_verified = models.BooleanField(
        default=False,
        help_text="Optional voluntary Google Review noted"
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active', db_index=True)
    notes = models.TextField(
        blank=True,
        help_text="Staff notes (e.g. preferred sarees or 3D candle scents)"
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Customer Stamp Card"
        verbose_name_plural = "Customer Stamp Cards"
        ordering = ['-updated_at']

    def __str__(self):
        return f"{self.customer_name} ({self.phone_number}) — {self.current_stamps}/5 Stamps"

    def clean_phone(self):
        """Clean phone number of spaces, hyphens, and non-digits."""
        return "".join(c for c in self.phone_number if c.isdigit())

    def save(self, *args, **kwargs):
        if not self.card_number:
            digits = self.clean_phone()
            base = f"MS-{digits[-10:] if len(digits) >= 10 else digits or 'VIP'}"
            candidate = base
            counter = 1
            while CustomerStampCard.objects.filter(card_number=candidate).exclude(pk=self.pk).exists():
                candidate = f"{base}-{counter}"
                counter += 1
            self.card_number = candidate
        if self.current_stamps >= 5 and self.status == 'active':
            self.status = 'completed'
        super().save(*args, **kwargs)

    @property
    def remaining_stamps(self):
        return max(0, 5 - min(self.current_stamps, 5))

    @property
    def is_reward_unlocked(self):
        return self.current_stamps >= 5

    @property
    def is_reward_redeemed(self):
        return self.status == 'redeemed' or self.redemptions.filter(status='redeemed', cycle_number=max(1, self.cards_completed)).exists()

    def add_stamp(self, count=1, staff_note=None):
        """Increment stamp count up to 5 per cycle, update lifetime total, and handle completion."""
        was_below_5 = self.current_stamps < 5
        self.current_stamps = min(5, self.current_stamps + count)
        self.total_stamps_accumulated += count
        if was_below_5 and self.current_stamps >= 5:
            self.status = 'completed'
            self.cards_completed += 1
        if staff_note:
            self.notes = f"{staff_note}\n{self.notes}".strip()
        self.save()

    def remove_stamp(self, count=1):
        """Safely decrement stamp count."""
        if self.current_stamps >= count:
            self.current_stamps -= count
            if self.total_stamps_accumulated >= count:
                self.total_stamps_accumulated -= count
            if self.current_stamps < 5 and self.status in ('completed', 'vip'):
                self.status = 'active'
            self.save()

    def get_progress_percent(self):
        """Percentage progress toward 5 stamps (max 100%)."""
        return min(int((self.current_stamps / 5) * 100), 100)

    def get_unlocked_rewards(self):
        """Only Stamp 5 unlocks the physical reward."""
        if self.current_stamps < 5:
            return StampReward.objects.none()
        return StampReward.objects.filter(is_active=True, stamp_number=5)

    def get_next_reward(self):
        """The upcoming milestone."""
        return StampReward.objects.filter(is_active=True, stamp_number__gt=self.current_stamps).order_by('stamp_number').first()

    def get_whatsapp_share_url(self, request=None):
        """Generate a WhatsApp message link to notify customer of their live card status."""
        clean_num = self.clean_phone()
        if not clean_num:
            return "#"
        msg = (
            f"Namaste {self.customer_name}! ✦\n"
            f"Your Mithila Sutra Privilege Stamp Card has been updated:\n\n"
            f"🎫 Member ID: {self.card_number}\n"
            f"⭐ Active Stamps: {self.current_stamps}/5 Stamps\n"
            f"🏆 Status: {self.get_status_display()}\n"
        )
        if self.current_stamps >= 5:
            msg += "👑 Congratulations! You have completed all 5 stamps and unlocked your Grand Reward!\n"
        else:
            msg += f"✨ You're {self.remaining_stamps} out of 5 stamps away from completing your journey.\n"

        lookup_url = f"{request.build_absolute_uri(reverse('stamp_card')) if request else '/stamp-card/'}?phone={self.phone_number}"
        msg += f"\nView your live card online anytime:\n{lookup_url}\n\n"
        msg += "Mithila Sutra Atelier"
        return f"https://wa.me/{clean_num}?text={urllib.parse.quote(msg)}"


class StampRedemption(models.Model):
    """
    Log of Stamp 5 reward redemptions with unique reference & duplicate prevention.
    """
    REDEMPTION_STATUS_CHOICES = [
        ('unlocked', 'Available for Redemption'),
        ('redeemed', 'Redeemed'),
        ('expired', 'Expired'),
    ]

    card = models.ForeignKey(CustomerStampCard, on_delete=models.CASCADE, related_name='redemptions')
    reward = models.ForeignKey(StampReward, on_delete=models.CASCADE, related_name='redemptions')
    redemption_code = models.CharField(max_length=40, unique=True, blank=True)
    cycle_number = models.PositiveSmallIntegerField(default=1)
    status = models.CharField(max_length=20, choices=REDEMPTION_STATUS_CHOICES, default='redeemed', db_index=True)
    redeemed_by = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='processed_redemptions'
    )
    redeemed_at = models.DateTimeField(auto_now_add=True)
    is_delivered = models.BooleanField(
        default=True,
        help_text="Check if the physical reward item has been handed over or dispatched"
    )
    notes = models.CharField(
        max_length=255,
        blank=True,
        help_text="Dispatch tracking, courier note, or handover reference"
    )

    class Meta:
        verbose_name = "Stamp Reward Redemption"
        verbose_name_plural = "Stamp Reward Redemptions"
        ordering = ['-redeemed_at']
        unique_together = [('card', 'reward', 'cycle_number')]

    def save(self, *args, **kwargs):
        if not self.redemption_code:
            import uuid
            self.redemption_code = f"MS-RWD-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.redemption_code}: {self.card.customer_name} — {self.reward.title}"


class StampAuditLog(models.Model):
    """
    Immutable audit log for every stamp issuance, correction, or redemption.
    Prevents duplicate issuance for the same qualifying transaction reference.
    """
    ACTION_CHOICES = [
        ('create', 'Member Enrolled'),
        ('issue', 'Stamp Issued'),
        ('correct', 'Authorized Correction'),
        ('redeem', 'Reward Redeemed'),
    ]

    card = models.ForeignKey(CustomerStampCard, on_delete=models.CASCADE, related_name='audit_logs')
    action = models.CharField(max_length=20, choices=ACTION_CHOICES, db_index=True)
    stamps_delta = models.SmallIntegerField(default=0)
    stamps_after = models.PositiveSmallIntegerField(default=0)
    reason = models.CharField(max_length=255)
    transaction_ref = models.CharField(
        max_length=80,
        blank=True,
        db_index=True,
        help_text="Optional invoice/order reference to prevent duplicate stamp issuance"
    )
    staff_user = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='stamp_audit_logs'
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "Stamp Audit Log"
        verbose_name_plural = "Stamp Audit Logs"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.card.card_number} | {self.get_action_display()} ({self.stamps_delta:+d}) by {self.staff_user}"


# ==============================================================================
# BUSINESS INTELLIGENCE & ANALYTICS MODELS
# ==============================================================================

class PageViewEvent(models.Model):
    """
    Privacy-conscious website traffic and product view analytics.
    Uses anonymous session/cookie visitor_id without storing raw IP addresses.
    """
    DEVICE_CHOICES = [
        ('mobile', 'Mobile'),
        ('tablet', 'Tablet'),
        ('desktop', 'Desktop'),
    ]

    visitor_id = models.CharField(max_length=64, db_index=True)
    is_returning = models.BooleanField(default=False, db_index=True)
    path = models.CharField(max_length=255, db_index=True)
    page_title = models.CharField(max_length=120, blank=True)
    referrer = models.CharField(max_length=255, blank=True)
    traffic_source = models.CharField(max_length=50, default='Direct', db_index=True)
    utm_campaign = models.CharField(max_length=100, blank=True, db_index=True)
    device_type = models.CharField(max_length=20, choices=DEVICE_CHOICES, default='desktop', db_index=True)
    country = models.CharField(max_length=64, default='Nepal', db_index=True)
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='view_events'
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "Page View Event"
        verbose_name_plural = "Page View Events"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['created_at', 'traffic_source']),
            models.Index(fields=['created_at', 'device_type']),
            models.Index(fields=['product', 'created_at']),
        ]

    def __str__(self):
        return f"{self.path} ({self.device_type}) at {self.created_at:%Y-%m-%d %H:%M}"


class WhatsAppEnquiry(models.Model):
    """
    Tracks WhatsApp enquiry clicks (with unique event_uid deduplication)
    and lets the business owner manage enquiry status, notes, and follow-ups.
    """
    STATUS_CHOICES = [
        ('new', 'New Enquiry'),
        ('contacted', 'Contacted'),
        ('interested', 'Interested'),
        ('follow_up', 'Follow-up Required'),
        ('confirmed', 'Confirmed Order'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    SOURCE_CHOICES = [
        ('hero', 'Homepage Hero'),
        ('product_card', 'Product Card'),
        ('product_detail', 'Product Detail'),
        ('collections', 'Collections'),
        ('contact', 'Contact Page'),
        ('floating_button', 'Floating Button'),
        ('stamp_card', 'Stamp Card'),
        ('navbar', 'Navigation Bar'),
        ('manual', 'Manual Entry'),
    ]

    reference = models.CharField(max_length=32, unique=True, blank=True)
    event_uid = models.CharField(max_length=64, unique=True, null=True, blank=True)
    visitor_id = models.CharField(max_length=64, blank=True, db_index=True)
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='whatsapp_enquiries'
    )
    source = models.CharField(max_length=30, choices=SOURCE_CHOICES, default='product_card', db_index=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new', db_index=True)
    customer_name = models.CharField(max_length=120, blank=True, help_text="Optional: only if voluntarily provided")
    customer_phone = models.CharField(max_length=30, blank=True, help_text="Optional: only if voluntarily provided")
    notes = models.TextField(blank=True)
    follow_up_date = models.DateField(null=True, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "WhatsApp Enquiry"
        verbose_name_plural = "WhatsApp Enquiries"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['source', 'created_at']),
        ]

    def save(self, *args, **kwargs):
        if not self.reference:
            import uuid
            from django.utils import timezone
            date_part = timezone.now().strftime('%y%m%d')
            self.reference = f"WA-{date_part}-{uuid.uuid4().hex[:5].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        prod = self.product.name if self.product else self.get_source_display()
        return f"{self.reference} — {prod} ({self.get_status_display()})"
