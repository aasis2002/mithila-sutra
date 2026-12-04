import re
from django import forms
from .models import (
    Category, Product, ProductImage, SiteSettings, ContactInquiry,
    StampReward, CustomerStampCard, StampRedemption
)


class MultipleFileInput(forms.FileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput(attrs={
            'class': 'w-full text-sm text-slate-500 file:mr-4 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-medium file:bg-slate-900 file:text-white hover:file:bg-slate-800 cursor-pointer',
            'multiple': True,
        }))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_file_clean = super().clean
        if isinstance(data, (list, tuple)):
            result = [single_file_clean(d, initial) for d in data]
        else:
            result = single_file_clean(data, initial)
        return result


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'slug', 'description', 'image', 'is_featured', 'order']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-300 focus:ring-2 focus:ring-slate-900 focus:border-slate-900 transition-all text-sm',
                'placeholder': "e.g. Bespoke Tailoring"
            }),
            'slug': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-300 focus:ring-2 focus:ring-slate-900 focus:border-slate-900 transition-all text-sm',
                'placeholder': 'Leave blank to auto-generate'
            }),
            'description': forms.Textarea(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-300 focus:ring-2 focus:ring-slate-900 focus:border-slate-900 transition-all text-sm',
                'rows': 3,
                'placeholder': 'Brief summary of this product category...'
            }),
            'image': forms.FileInput(attrs={
                'class': 'w-full text-sm text-slate-500 file:mr-4 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-medium file:bg-slate-900 file:text-white hover:file:bg-slate-800 cursor-pointer'
            }),
            'is_featured': forms.CheckboxInput(attrs={
                'class': 'h-4 w-4 text-slate-900 focus:ring-slate-900 border-slate-300 rounded'
            }),
            'order': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-300 focus:ring-2 focus:ring-slate-900 focus:border-slate-900 transition-all text-sm',
                'min': 0
            }),
        }


class ProductForm(forms.ModelForm):
    # Field to accept multiple image uploads
    additional_images = MultipleFileField(
        required=False,
        help_text="Select one or multiple images (JPG, PNG, WebP up to 5MB each)."
    )

    class Meta:
        model = Product
        fields = [
            'name', 'slug', 'category', 'sku', 'price', 'original_price',
            'stock_status', 'is_new_arrival', 'is_featured', 'display_order', 'is_active',
            'short_description', 'description', 'specifications'
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-300 focus:ring-2 focus:ring-slate-900 focus:border-slate-900 transition-all text-sm',
                'placeholder': 'e.g. Royal Merino Cashmere Overcoat'
            }),
            'slug': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-300 focus:ring-2 focus:ring-slate-900 focus:border-slate-900 transition-all text-sm',
                'placeholder': 'Leave blank to auto-generate'
            }),
            'category': forms.Select(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-300 focus:ring-2 focus:ring-slate-900 focus:border-slate-900 transition-all text-sm bg-white'
            }),
            'sku': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-300 focus:ring-2 focus:ring-slate-900 focus:border-slate-900 transition-all text-sm font-mono',
                'placeholder': 'WW-2026-COAT-01'
            }),
            'price': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-300 focus:ring-2 focus:ring-slate-900 focus:border-slate-900 transition-all text-sm',
                'step': '0.01',
                'placeholder': '495.00'
            }),
            'original_price': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-300 focus:ring-2 focus:ring-slate-900 focus:border-slate-900 transition-all text-sm',
                'step': '0.01',
                'placeholder': '620.00 (Optional MSRP)'
            }),
            'stock_status': forms.Select(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-300 focus:ring-2 focus:ring-slate-900 focus:border-slate-900 transition-all text-sm bg-white'
            }),
            'is_new_arrival': forms.CheckboxInput(attrs={
                'class': 'h-4 w-4 text-slate-900 focus:ring-slate-900 border-slate-300 rounded'
            }),
            'is_featured': forms.CheckboxInput(attrs={
                'class': 'h-4 w-4 text-slate-900 focus:ring-slate-900 border-slate-300 rounded'
            }),
            'display_order': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-300 focus:ring-2 focus:ring-slate-900 focus:border-slate-900 transition-all text-sm',
                'min': 0
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'h-4 w-4 text-slate-900 focus:ring-slate-900 border-slate-300 rounded'
            }),
            'short_description': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-300 focus:ring-2 focus:ring-slate-900 focus:border-slate-900 transition-all text-sm',
                'placeholder': 'A classic double-breasted coat made with double-faced Italian wool.'
            }),
            'description': forms.Textarea(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-300 focus:ring-2 focus:ring-slate-900 focus:border-slate-900 transition-all text-sm',
                'rows': 5,
                'placeholder': 'Full styling narrative, fit guidelines, material heritage...'
            }),
            'specifications': forms.Textarea(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-300 focus:ring-2 focus:ring-slate-900 focus:border-slate-900 transition-all text-sm font-mono',
                'rows': 4,
                'placeholder': '{"Material": "100% Cashmere", "Fit": "Tailored Regular", "Origin": "Florence, Italy", "Care": "Dry Clean Only"}'
            }),
        }

    def clean_additional_images(self):
        images = self.files.getlist('additional_images')
        for img in images:
            if img.size > 5 * 1024 * 1024:  # 5MB limit
                raise forms.ValidationError(f"File {img.name} exceeds the 5MB size limit.")
            ext = img.name.split('.')[-1].lower()
            if ext not in ['jpg', 'jpeg', 'png', 'webp', 'avif']:
                raise forms.ValidationError(f"File {img.name} has an unsupported format. Please use JPG, PNG, or WebP.")
        return images


class SiteSettingsForm(forms.ModelForm):
    class Meta:
        model = SiteSettings
        fields = [
            'site_name', 'tagline', 'logo', 'favicon',
            'whatsapp_number', 'whatsapp_default_message',
            'email', 'phone', 'address', 'google_maps_url', 'business_hours',
            'currency_symbol', 'currency_code',
            'hero_badge', 'hero_title', 'hero_subtitle',
            'about_story', 'about_mission',
            'stamp_program_active', 'stamp_program_title', 'stamp_program_subtitle', 'stamp_qualifying_rules',
            'stamp_instant_bonus_text', 'stamp_google_review_url',
            'instagram_url', 'facebook_url', 'tiktok_url', 'pinterest_url'
        ]
        widgets = {
            'site_name': forms.TextInput(attrs={'class': 'form-input-styled'}),
            'tagline': forms.TextInput(attrs={'class': 'form-input-styled'}),
            'whatsapp_number': forms.TextInput(attrs={
                'class': 'form-input-styled',
                'placeholder': '15550192834 (Digits only, including country code)'
            }),
            'whatsapp_default_message': forms.Textarea(attrs={'class': 'form-input-styled', 'rows': 2}),
            'email': forms.EmailInput(attrs={'class': 'form-input-styled'}),
            'phone': forms.TextInput(attrs={'class': 'form-input-styled'}),
            'address': forms.Textarea(attrs={'class': 'form-input-styled', 'rows': 2, 'placeholder': 'Namuna Marg, Biratnagar-01, Morang, Nepal'}),
            'google_maps_url': forms.URLInput(attrs={'class': 'form-input-styled', 'placeholder': 'https://maps.app.goo.gl/... (Google Business Profile link)'}),
            'business_hours': forms.TextInput(attrs={'class': 'form-input-styled', 'placeholder': 'Sun - Fri: 10:00 AM - 7:00 PM NPT'}),
            'currency_symbol': forms.TextInput(attrs={'class': 'form-input-styled', 'placeholder': 'रू'}),
            'currency_code': forms.TextInput(attrs={'class': 'form-input-styled', 'placeholder': 'NPR'}),
            'hero_badge': forms.TextInput(attrs={'class': 'form-input-styled', 'placeholder': '🇳🇵 Biratnagar-01, Morang & Nationwide Nepal'}),
            'hero_title': forms.TextInput(attrs={'class': 'form-input-styled', 'placeholder': 'Artisanal Craftsmanship, Designed for Modern Living'}),
            'hero_subtitle': forms.Textarea(attrs={'class': 'form-input-styled', 'rows': 3, 'placeholder': 'Curated wardrobe staples, bespoke tailoring, and sustainably crafted pieces. Discover luxury made personal.'}),
            'about_story': forms.Textarea(attrs={'class': 'form-input-styled', 'rows': 4}),
            'about_mission': forms.Textarea(attrs={'class': 'form-input-styled', 'rows': 3}),
            'stamp_program_active': forms.CheckboxInput(attrs={'class': 'h-5 w-5 text-[#651B32] focus:ring-[#C6A15B] border-slate-300 rounded'}),
            'stamp_program_title': forms.TextInput(attrs={'class': 'form-input-styled', 'placeholder': 'MITHILA SUTRA PRIVILEGE STAMP CARD'}),
            'stamp_program_subtitle': forms.Textarea(attrs={'class': 'form-input-styled', 'rows': 2}),
            'stamp_qualifying_rules': forms.Textarea(attrs={'class': 'form-input-styled', 'rows': 3}),
            'stamp_instant_bonus_text': forms.TextInput(attrs={'class': 'form-input-styled'}),
            'stamp_google_review_url': forms.URLInput(attrs={'class': 'form-input-styled', 'placeholder': 'https://maps.app.goo.gl/...'}),
            'instagram_url': forms.URLInput(attrs={'class': 'form-input-styled'}),
            'facebook_url': forms.URLInput(attrs={'class': 'form-input-styled'}),
            'tiktok_url': forms.URLInput(attrs={'class': 'form-input-styled'}),
            'pinterest_url': forms.URLInput(attrs={'class': 'form-input-styled'}),
        }

    def clean_whatsapp_number(self):
        number = self.cleaned_data.get('whatsapp_number', '')
        clean_num = "".join(c for c in number if c.isdigit())
        if len(clean_num) < 7 or len(clean_num) > 16:
            raise forms.ValidationError(
                "Please enter a valid WhatsApp international phone number with country code (7 to 15 digits, e.g. 15550192834)."
            )
        return clean_num


class ContactInquiryForm(forms.ModelForm):
    class Meta:
        model = ContactInquiry
        fields = ['name', 'email', 'phone', 'subject', 'message']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-stone-200 dark:border-[#26262C] bg-white dark:bg-[#121216] text-slate-900 dark:text-white placeholder-slate-400 dark:placeholder-slate-500 focus:ring-2 focus:ring-[#D4AF37] dark:focus:ring-[#D4AF37] focus:border-transparent transition-all text-sm',
                'placeholder': 'Your Full Name',
                'required': True
            }),
            'email': forms.EmailInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-stone-200 dark:border-[#26262C] bg-white dark:bg-[#121216] text-slate-900 dark:text-white placeholder-slate-400 dark:placeholder-slate-500 focus:ring-2 focus:ring-[#D4AF37] dark:focus:ring-[#D4AF37] focus:border-transparent transition-all text-sm',
                'placeholder': 'your.email@example.com',
                'required': True
            }),
            'phone': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-stone-200 dark:border-[#26262C] bg-white dark:bg-[#121216] text-slate-900 dark:text-white placeholder-slate-400 dark:placeholder-slate-500 focus:ring-2 focus:ring-[#D4AF37] dark:focus:ring-[#D4AF37] focus:border-transparent transition-all text-sm',
                'placeholder': '+977 98XXXXXXXX (or International)'
            }),
            'subject': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-stone-200 dark:border-[#26262C] bg-white dark:bg-[#121216] text-slate-900 dark:text-white placeholder-slate-400 dark:placeholder-slate-500 focus:ring-2 focus:ring-[#D4AF37] dark:focus:ring-[#D4AF37] focus:border-transparent transition-all text-sm',
                'placeholder': 'Subject / Inquiry topic'
            }),
            'message': forms.Textarea(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-stone-200 dark:border-[#26262C] bg-white dark:bg-[#121216] text-slate-900 dark:text-white placeholder-slate-400 dark:placeholder-slate-500 focus:ring-2 focus:ring-[#D4AF37] dark:focus:ring-[#D4AF37] focus:border-transparent transition-all text-sm',
                'rows': 4,
                'placeholder': 'Tell us about the pieces you are interested in, sizing requirements, or bespoke orders...',
                'required': True
            }),
        }


class CustomerStampCardForm(forms.ModelForm):
    """
    Form for creating and editing customer stamp cards in the staff dashboard.
    """
    class Meta:
        model = CustomerStampCard
        fields = [
            'customer_name', 'phone_number', 'email', 'current_stamps',
            'status', 'google_review_verified', 'notes'
        ]
        widgets = {
            'customer_name': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-[#D4AF37] focus:border-[#D4AF37] text-sm',
                'placeholder': 'e.g. Pooja Shrestha'
            }),
            'phone_number': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-[#D4AF37] focus:border-[#D4AF37] text-sm font-mono',
                'placeholder': 'e.g. 9801234567 or +977 9801234567'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-[#D4AF37] focus:border-[#D4AF37] text-sm',
                'placeholder': 'customer@example.com (optional)'
            }),
            'current_stamps': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-[#D4AF37] focus:border-[#D4AF37] text-sm',
                'min': 0,
                'max': 10
            }),
            'status': forms.Select(attrs={
                'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-[#D4AF37] focus:border-[#D4AF37] text-sm bg-white'
            }),
            'google_review_verified': forms.CheckboxInput(attrs={
                'class': 'h-5 w-5 text-[#D4AF37] focus:ring-[#D4AF37] border-slate-300 rounded'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-[#D4AF37] focus:border-[#D4AF37] text-sm',
                'rows': 3,
                'placeholder': 'Internal notes (e.g. verified 5-star review, purchased Banarasi silk saree, preferred fragrance: Cedarwood)'
            }),
        }

    def clean_phone_number(self):
        phone = self.cleaned_data.get('phone_number', '')
        digits = "".join(c for c in phone if c.isdigit())
        if len(digits) < 7:
            raise forms.ValidationError("Please enter a valid phone number (at least 7 digits).")
        return phone


class StampRewardForm(forms.ModelForm):
    """
    Form for administrators to edit or create milestone rewards.
    Allows changing title, subtitle, icon, value in NPR, badge text, and reward description.
    """
    class Meta:
        model = StampReward
        fields = [
            'stamp_number', 'title', 'subtitle', 'icon',
            'is_milestone_reward', 'badge_text', 'reward_value_npr',
            'reward_description', 'is_active', 'order'
        ]
        widgets = {
            'stamp_number': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-[#D4AF37] focus:border-[#D4AF37] text-sm',
                'min': 1,
                'max': 20
            }),
            'title': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-[#D4AF37] focus:border-[#D4AF37] text-sm',
                'placeholder': "e.g. Free Candle Tin"
            }),
            'subtitle': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-[#D4AF37] focus:border-[#D4AF37] text-sm',
                'placeholder': "e.g. Your Mithila Sutra journey begins."
            }),
            'icon': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-[#D4AF37] focus:border-[#D4AF37] text-sm text-center text-lg',
                'placeholder': "⭐, 🎁, 🕯️, 🥻, 🏆"
            }),
            'is_milestone_reward': forms.CheckboxInput(attrs={
                'class': 'h-5 w-5 text-[#D4AF37] focus:ring-[#D4AF37] border-slate-300 rounded'
            }),
            'badge_text': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-[#D4AF37] focus:border-[#D4AF37] text-sm',
                'placeholder': "e.g. Grand Reward (Stamp 5)"
            }),
            'reward_value_npr': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-[#D4AF37] focus:border-[#D4AF37] text-sm',
                'placeholder': "e.g. Handcrafted 3D Candle Gift Set"
            }),
            'reward_description': forms.Textarea(attrs={
                'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-[#D4AF37] focus:border-[#D4AF37] text-sm',
                'rows': 3,
                'placeholder': "Explain the reward, how it is claimed, or delivery details..."
            }),
            'expiry_days': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-[#D4AF37] focus:border-[#D4AF37] text-sm',
                'min': 0
            }),
            'order': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-[#D4AF37] focus:border-[#D4AF37] text-sm',
                'min': 0
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'h-5 w-5 text-[#D4AF37] focus:ring-[#D4AF37] border-slate-300 rounded'
            }),
        }


class StampRedemptionForm(forms.ModelForm):
    """
    Form for logging reward redemptions.
    """
    class Meta:
        model = StampRedemption
        fields = ['reward', 'is_delivered', 'notes']
        widgets = {
            'reward': forms.Select(attrs={
                'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-[#D4AF37] focus:border-[#D4AF37] text-sm bg-white'
            }),
            'is_delivered': forms.CheckboxInput(attrs={
                'class': 'h-5 w-5 text-[#D4AF37] focus:ring-[#D4AF37] border-slate-300 rounded'
            }),
            'notes': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-xl border border-slate-300 focus:ring-2 focus:ring-[#D4AF37] focus:border-[#D4AF37] text-sm',
                'placeholder': "Courier tracking, order #, or dispatch notes"
            }),
        }


class CustomerLookupForm(forms.Form):
    """
    Public lookup form for customers on the storefront to check their digital card.
    """
    phone = forms.CharField(
        max_length=30,
        required=True,
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter your registered phone or WhatsApp number...',
            'class': 'w-full px-5 py-3.5 rounded-2xl bg-white dark:bg-[#1C1612] border-2 border-[#D4AF37]/50 text-[#080706] dark:text-white placeholder-[#30251D]/50 dark:placeholder-[#BAA99B]/50 focus:outline-none focus:border-[#D4AF37] text-sm sm:text-base font-mono shadow-xs'
        })
    )
