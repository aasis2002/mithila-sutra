from django.contrib import admin
from django.utils.html import format_html
from .models import (
    Category, Product, ProductImage, SiteSettings, ContactInquiry,
    StampReward, CustomerStampCard, StampRedemption, StampAuditLog,
    PageViewEvent, WhatsAppEnquiry
)


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ('image', 'image_preview', 'alt_text', 'is_primary', 'order')
    readonly_fields = ('image_preview',)

    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="width: 60px; height: 60px; object-fit: cover; border-radius: 4px;" />',
                obj.image.url
            )
        return "-"
    image_preview.short_description = "Preview"


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'is_featured', 'order', 'total_products', 'created_at')
    list_editable = ('is_featured', 'order')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}
    list_filter = ('is_featured', 'created_at')

    def total_products(self, obj):
        return obj.products.count()
    total_products.short_description = "Products"


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'name', 'thumb_preview', 'category', 'price',
        'stock_status', 'is_new_arrival', 'is_featured', 'display_order', 'is_active', 'views_count', 'created_at'
    )
    list_editable = ('stock_status', 'is_new_arrival', 'is_featured', 'display_order', 'is_active')
    list_filter = ('category', 'stock_status', 'is_new_arrival', 'is_featured', 'is_active', 'created_at')
    search_fields = ('name', 'sku', 'short_description', 'description')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [ProductImageInline]
    ordering = ('display_order', '-is_new_arrival', '-is_featured', '-created_at')
    
    fieldsets = (
        ("Basic Information", {
            'fields': ('name', 'slug', 'category', 'sku', 'short_description', 'description')
        }),
        ("Pricing & Showcase Visibility", {
            'fields': ('price', 'original_price', 'stock_status', 'is_new_arrival', 'is_featured', 'display_order', 'is_active')
        }),
        ("Specifications & Meta", {
            'fields': ('specifications', 'views_count')
        }),
    )
    readonly_fields = ('views_count',)

    def thumb_preview(self, obj):
        img = obj.primary_image
        if img and img.image:
            return format_html(
                '<img src="{}" style="width: 45px; height: 45px; object-fit: cover; border-radius: 6px;" />',
                img.image.url
            )
        return format_html('<span style="color: #999;">No image</span>')
    thumb_preview.short_description = "Thumb"


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    list_display = ('site_name', 'hero_badge', 'whatsapp_number', 'email', 'phone')
    fieldsets = (
        ("Homepage Hero Banner (Live Showcase)", {
            'fields': ('hero_badge', 'hero_title', 'hero_subtitle'),
            'description': "Configure the prominent hero banner shown at the top of the homepage. You can update the location badge, headline, and subtitle here anytime."
        }),
        ("Store Identity & Branding", {
            'fields': ('site_name', 'tagline', 'logo', 'favicon')
        }),
        ("Store Location & Contact Information", {
            'fields': ('address', 'google_maps_url', 'phone', 'email', 'business_hours')
        }),
        ("WhatsApp Concierge Integration", {
            'fields': ('whatsapp_number', 'whatsapp_default_message'),
            'description': "Direct WhatsApp inquiries will open this phone number with the prefilled message."
        }),
        ("Privilege Stamp Card Program", {
            'fields': ('stamp_program_active', 'stamp_program_title', 'stamp_program_subtitle', 'stamp_qualifying_rules', 'stamp_google_review_url'),
            'description': "Configure the 5-Stamp Privilege Card program, qualifying rules, and optional voluntary Google review link."
        }),
        ("Currency & Regional Settings", {
            'fields': ('currency_symbol', 'currency_code')
        }),
        ("Atelier Story & Social Channels", {
            'fields': ('about_story', 'about_mission', 'instagram_url', 'facebook_url', 'tiktok_url', 'pinterest_url'),
            'classes': ('collapse',)
        }),
    )

    def has_add_permission(self, request):
        # Enforce singleton
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ContactInquiry)
class ContactInquiryAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'subject', 'product', 'is_read', 'created_at')
    list_filter = ('is_read', 'created_at')
    search_fields = ('name', 'email', 'subject', 'message')
    readonly_fields = ('name', 'email', 'phone', 'subject', 'message', 'product', 'created_at')


class StampRedemptionInline(admin.TabularInline):
    model = StampRedemption
    extra = 0
    fields = ('reward', 'redeemed_at', 'is_delivered', 'notes')
    readonly_fields = ('redeemed_at',)


@admin.register(StampReward)
class StampRewardAdmin(admin.ModelAdmin):
    list_display = (
        'stamp_number', 'icon_preview', 'title', 'subtitle',
        'reward_value_npr', 'is_milestone_reward', 'badge_text', 'is_active', 'order'
    )
    list_editable = ('is_milestone_reward', 'is_active', 'order')
    list_filter = ('is_milestone_reward', 'is_active')
    search_fields = ('title', 'subtitle', 'reward_description', 'reward_value_npr')
    ordering = ('stamp_number', 'order')

    def icon_preview(self, obj):
        return format_html('<span style="font-size: 1.25rem;">{}</span>', obj.icon)
    icon_preview.short_description = "Icon"


@admin.register(CustomerStampCard)
class CustomerStampCardAdmin(admin.ModelAdmin):
    list_display = (
        'card_number', 'customer_name', 'phone_number',
        'stamp_progress', 'status', 'google_review_verified', 'updated_at'
    )
    list_filter = ('status', 'google_review_verified', 'created_at')
    search_fields = ('customer_name', 'phone_number', 'card_number', 'notes')
    readonly_fields = ('card_number', 'total_stamps_accumulated', 'cards_completed', 'created_at', 'updated_at')
    inlines = [StampRedemptionInline]

    fieldsets = (
        ("Patron Profile", {
            'fields': ('card_number', 'customer_name', 'phone_number', 'email', 'status')
        }),
        ("Stamp Progress", {
            'fields': ('current_stamps', 'total_stamps_accumulated', 'cards_completed', 'google_review_verified')
        }),
        ("Internal Atelier Notes", {
            'fields': ('notes', 'created_at', 'updated_at')
        }),
    )

    def stamp_progress(self, obj):
        filled = min(obj.current_stamps, 5)
        unfilled = max(0, 5 - filled)
        stars = '★' * filled + '☆' * unfilled
        color = '#C6A15B' if filled >= 5 else ('#651B32' if filled >= 3 else '#6366F1')
        return format_html(
            '<span style="font-family: monospace; font-size: 1.1rem; color: {};">{}</span> (<b>{}/5</b>)',
            color, stars, filled
        )
    stamp_progress.short_description = "Stamps (1-5)"


@admin.register(StampRedemption)
class StampRedemptionAdmin(admin.ModelAdmin):
    list_display = ('redemption_code', 'card', 'reward', 'status', 'redeemed_by', 'redeemed_at', 'is_delivered')
    list_filter = ('status', 'is_delivered', 'redeemed_at')
    search_fields = ('redemption_code', 'card__customer_name', 'card__phone_number', 'reward__title', 'notes')
    readonly_fields = ('redemption_code', 'redeemed_at')


@admin.register(StampAuditLog)
class StampAuditLogAdmin(admin.ModelAdmin):
    list_display = ('card', 'action', 'stamps_delta', 'stamps_after', 'transaction_ref', 'staff_user', 'created_at')
    list_filter = ('action', 'created_at')
    search_fields = ('card__card_number', 'card__customer_name', 'transaction_ref', 'reason')
    readonly_fields = ('card', 'action', 'stamps_delta', 'stamps_after', 'reason', 'transaction_ref', 'staff_user', 'created_at')


@admin.register(PageViewEvent)
class PageViewEventAdmin(admin.ModelAdmin):
    list_display = ('path', 'product', 'traffic_source', 'device_type', 'is_returning', 'country', 'created_at')
    list_filter = ('device_type', 'traffic_source', 'is_returning', 'created_at')
    search_fields = ('path', 'visitor_id', 'referrer', 'utm_campaign')
    readonly_fields = ('visitor_id', 'is_returning', 'path', 'page_title', 'referrer', 'traffic_source', 'utm_campaign', 'device_type', 'country', 'product', 'created_at')


@admin.register(WhatsAppEnquiry)
class WhatsAppEnquiryAdmin(admin.ModelAdmin):
    list_display = ('reference', 'product', 'source', 'status', 'customer_name', 'follow_up_date', 'created_at')
    list_editable = ('status', 'follow_up_date')
    list_filter = ('status', 'source', 'created_at')
    search_fields = ('reference', 'customer_name', 'customer_phone', 'notes', 'product__name')
    readonly_fields = ('reference', 'event_uid', 'visitor_id', 'created_at', 'updated_at')
