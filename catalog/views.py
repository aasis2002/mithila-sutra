import json
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import AuthenticationForm
from django.core.paginator import Paginator
from django.db.models import Q, Count, F
from django.http import JsonResponse, HttpResponseRedirect, HttpResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.generic import TemplateView, ListView, DetailView

from .models import (
    Category, Product, ProductImage, SiteSettings, ContactInquiry,
    StampReward, CustomerStampCard, StampRedemption, StampAuditLog
)
from .forms import (
    CategoryForm, ProductForm, SiteSettingsForm, ContactInquiryForm,
    CustomerStampCardForm, StampRewardForm, StampRedemptionForm, CustomerLookupForm
)


# ==============================================================================
# Helper Decorator for Staff Dashboard Access
# ==============================================================================
def staff_required(view_func):
    """Ensure user is logged in and is staff."""
    decorated_view = user_passes_test(
        lambda u: u.is_authenticated and (u.is_staff or u.is_superuser),
        login_url='dashboard_login'
    )(view_func)
    return decorated_view


# ==============================================================================
# PUBLIC STOREFRONT VIEWS
# ==============================================================================

class HomeView(TemplateView):
    template_name = 'store/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Featured categories
        context['featured_categories'] = Category.objects.filter(is_featured=True).order_by('order')[:6]
        if not context['featured_categories'].exists():
            context['featured_categories'] = Category.objects.all().order_by('order')[:6]

        # Featured products
        context['featured_products'] = Product.objects.filter(
            is_active=True, is_featured=True
        ).select_related('category').prefetch_related('images').order_by('display_order', '-created_at')[:8]

        # Handcrafted Sarees showcase
        context['saree_category'] = Category.objects.filter(slug='silk-sarees').first()
        context['saree_products'] = Product.objects.filter(
            is_active=True, category__slug='silk-sarees'
        ).select_related('category').prefetch_related('images').order_by('display_order', '-is_featured', '-created_at')[:4]

        # Dedicated 3D Candle Sanctuary Products
        context['candle_category'] = Category.objects.filter(slug='artisanal-candles').first()
        context['candle_products'] = Product.objects.filter(
            is_active=True, category__slug='artisanal-candles'
        ).select_related('category').prefetch_related('images').order_by('display_order', '-is_featured', '-created_at')[:4]
        if not context['candle_products'].exists():
            context['candle_products'] = Product.objects.filter(
                is_active=True, name__icontains='candle'
            ).select_related('category').prefetch_related('images').order_by('display_order', '-created_at')[:4]

        # New Arrivals (dynamically fetched from DB: is_new_arrival=True first, fallback to newest)
        new_arrivals = Product.objects.filter(
            is_active=True, is_new_arrival=True
        ).select_related('category').prefetch_related('images').order_by('display_order', '-created_at')[:8]
        if not new_arrivals.exists():
            new_arrivals = Product.objects.filter(
                is_active=True
            ).select_related('category').prefetch_related('images').order_by('display_order', '-created_at')[:8]
        context['new_arrivals'] = new_arrivals
        context['latest_products'] = new_arrivals

        # Curated Gallery Images
        context['gallery_images'] = ProductImage.objects.filter(
            product__is_active=True
        ).select_related('product', 'product__category').order_by('-is_primary', 'order', '-created_at')[:9]

        # Total counts
        context['total_products'] = Product.objects.filter(is_active=True).count()
        return context


class NewArrivalsView(ListView):
    """Dedicated showcase page for New Arrivals ordered by display_order and created_at."""
    model = Product
    template_name = 'store/new_arrivals.html'
    context_object_name = 'products'
    paginate_by = 12

    def get_queryset(self):
        qs = Product.objects.filter(
            is_active=True, is_new_arrival=True
        ).select_related('category').prefetch_related('images').order_by('display_order', '-created_at')
        if not qs.exists():
            qs = Product.objects.filter(
                is_active=True
            ).select_related('category').prefetch_related('images').order_by('display_order', '-created_at')
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.annotate(
            active_count=Count('products', filter=Q(products__is_active=True))
        ).order_by('order', 'name')
        return context


class GalleryView(TemplateView):
    """Interactive Brand & Craftsmanship Gallery with Lightbox viewing."""
    template_name = 'store/gallery.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        all_images = ProductImage.objects.filter(
            product__is_active=True
        ).select_related('product', 'product__category').order_by('-is_primary', 'order', '-created_at')
        context['gallery_images'] = all_images
        context['categories'] = Category.objects.all().order_by('order', 'name')
        return context


class ProductListView(ListView):
    model = Product
    template_name = 'store/product_list.html'
    context_object_name = 'products'
    paginate_by = 12

    def get_queryset(self):
        queryset = Product.objects.filter(is_active=True).select_related('category').prefetch_related('images')
        
        # Fuzzy Search query with typo tolerance & multi-term matching
        query = self.request.GET.get('q', '').strip()
        if query:
            import difflib
            from django.db.models import Case, When
            terms = query.split()
            
            # Step 1: Multi-term substring query
            term_q = Q()
            for term in terms:
                term_q &= (
                    Q(name__icontains=term) |
                    Q(short_description__icontains=term) |
                    Q(description__icontains=term) |
                    Q(sku__icontains=term) |
                    Q(category__name__icontains=term)
                )
            exact_matches = queryset.filter(term_q)
            
            # Step 2: Fuzzy scoring across all products for typos / close variations
            q_lower = query.lower()
            all_products = list(queryset)
            exact_ids = set(exact_matches.values_list('id', flat=True)) if exact_matches.exists() else set()
            
            fuzzy_scored = []
            for p in all_products:
                p_name_lower = p.name.lower()
                cat_name_lower = p.category.name.lower() if p.category else ''
                desc_words = (p.description or '').lower().split()[:25]
                
                ratio_name = difflib.SequenceMatcher(None, q_lower, p_name_lower).ratio()
                ratio_cat = difflib.SequenceMatcher(None, q_lower, cat_name_lower).ratio() if cat_name_lower else 0
                max_ratio = max(ratio_name, ratio_cat)
                
                name_words = p_name_lower.split() + cat_name_lower.split() + desc_words
                close_words = difflib.get_close_matches(q_lower, name_words, n=1, cutoff=0.68)
                is_sub = any(t in p_name_lower or t in cat_name_lower for t in terms)
                
                if p.id in exact_ids:
                    score = 1.0 + max_ratio
                elif is_sub:
                    score = 0.85 + max_ratio
                elif close_words:
                    score = 0.70 + max_ratio
                elif max_ratio >= 0.45:
                    score = max_ratio
                else:
                    score = 0
                
                if score >= 0.45:
                    fuzzy_scored.append((p.id, score))
            
            if fuzzy_scored:
                fuzzy_scored.sort(key=lambda x: x[1], reverse=True)
                ordered_ids = [fid for fid, _ in fuzzy_scored]
                order_case = Case(*[When(pk=pk, then=pos) for pos, pk in enumerate(ordered_ids)])
                queryset = queryset.filter(id__in=ordered_ids).order_by(order_case)
            else:
                queryset = exact_matches

        # Category filter
        category_slug = self.request.GET.get('category', '').strip()
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)

        # Stock status filter
        stock = self.request.GET.get('stock', '').strip()
        if stock and stock != 'all':
            queryset = queryset.filter(stock_status=stock)

        # Price range filter
        min_price = self.request.GET.get('min_price', '').strip()
        max_price = self.request.GET.get('max_price', '').strip()
        if min_price.isdigit():
            queryset = queryset.filter(price__gte=float(min_price))
        if max_price.isdigit():
            queryset = queryset.filter(price__lte=float(max_price))

        # Sorting
        sort = self.request.GET.get('sort', 'featured')
        if sort == 'price_asc':
            queryset = queryset.order_by(F('price').asc(nulls_last=True))
        elif sort == 'price_desc':
            queryset = queryset.order_by(F('price').desc(nulls_last=True))
        elif sort == 'newest':
            queryset = queryset.order_by('-is_new_arrival', 'display_order', '-created_at')
        elif sort == 'name_asc':
            queryset = queryset.order_by('name')
        else:  # 'featured'
            queryset = queryset.order_by('display_order', '-is_featured', '-created_at')

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.annotate(
            active_count=Count('products', filter=Q(products__is_active=True))
        ).order_by('order', 'name')
        
        # Pass current filters to preserve in pagination links
        context['current_q'] = self.request.GET.get('q', '')
        context['current_category'] = self.request.GET.get('category', '')
        context['current_stock'] = self.request.GET.get('stock', '')
        context['current_sort'] = self.request.GET.get('sort', 'featured')
        context['current_min_price'] = self.request.GET.get('min_price', '')
        context['current_max_price'] = self.request.GET.get('max_price', '')
        
        # Selected category object if present
        if context['current_category']:
            context['selected_category_obj'] = Category.objects.filter(slug=context['current_category']).first()
        return context


class ProductDetailView(DetailView):
    model = Product
    template_name = 'store/product_detail.html'
    context_object_name = 'product'
    slug_url_kwarg = 'slug'

    def get_queryset(self):
        # Allow staff to preview inactive products
        if self.request.user.is_authenticated and self.request.user.is_staff:
            return Product.objects.all().select_related('category').prefetch_related('images')
        return Product.objects.filter(is_active=True).select_related('category').prefetch_related('images')

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        # Increment view count
        Product.objects.filter(pk=obj.pk).update(views_count=F('views_count') + 1)
        obj.refresh_from_db(fields=['views_count'])
        return obj

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        product = self.object
        
        # Related products from same category
        if product.category:
            context['related_products'] = Product.objects.filter(
                category=product.category, is_active=True
            ).exclude(pk=product.pk).prefetch_related('images')[:4]
        else:
            context['related_products'] = Product.objects.filter(
                is_active=True
            ).exclude(pk=product.pk).prefetch_related('images')[:4]

        # Pre-computed WhatsApp inquiry link
        context['whatsapp_inquiry_url'] = product.get_whatsapp_url(self.request)
        
        # All gallery images
        context['images'] = product.images.all().order_by('-is_primary', 'order', 'id')
        return context


class CategoryListView(ListView):
    model = Category
    template_name = 'store/category_list.html'
    context_object_name = 'categories'

    def get_queryset(self):
        return Category.objects.annotate(
            active_count=Count('products', filter=Q(products__is_active=True))
        ).order_by('order', 'name')


class CategoryDetailView(ListView):
    template_name = 'store/category_detail.html'
    context_object_name = 'products'
    paginate_by = 12

    def get_queryset(self):
        self.category = get_object_or_404(Category, slug=self.kwargs['slug'])
        return Product.objects.filter(
            category=self.category, is_active=True
        ).select_related('category').prefetch_related('images').order_by('-is_featured', '-created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['category'] = self.category
        context['other_categories'] = Category.objects.exclude(pk=self.category.pk).order_by('order')[:6]
        return context


class AboutView(TemplateView):
    template_name = 'store/about.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        settings = SiteSettings.load()
        clean_num = settings.clean_whatsapp_number()
        import urllib.parse
        encoded_addr = urllib.parse.quote(settings.address)
        default_maps_url = f"https://www.google.com/maps/search/?api=1&query={encoded_addr}"
        context['google_maps_studio_url'] = settings.google_maps_url or default_maps_url
        review_wa_text = f"Hello {settings.site_name} Concierge, I would like to leave feedback and review your collection from Biratnagar-01."
        context['feedback_whatsapp_url'] = f"https://wa.me/{clean_num}?text={urllib.parse.quote(review_wa_text)}"
        context['google_review_url'] = settings.stamp_google_review_url or context['google_maps_studio_url']
        return context


class StampCardView(TemplateView):
    template_name = 'store/stamp_card.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        settings = SiteSettings.load()
        clean_num = settings.clean_whatsapp_number()
        import urllib.parse
        encoded_addr = urllib.parse.quote(settings.address)
        context['settings_obj'] = settings

        # Five-Stamp Journey milestones (1 to 5)
        rewards = StampReward.objects.filter(is_active=True, stamp_number__lte=5).order_by('stamp_number', 'order')
        context['rewards'] = rewards
        context['final_reward'] = rewards.filter(stamp_number=5).first()

        # Voluntary feedback invitation (never tied to rewards)
        context['google_review_url'] = settings.stamp_google_review_url or f"https://www.google.com/maps/search/?api=1&query={encoded_addr}+Mithila+Sutra"

        # Customer Live Card Lookup by Membership ID or Phone
        phone_query = self.request.GET.get('phone', '').strip()
        context['lookup_form'] = CustomerLookupForm(initial={'phone': phone_query} if phone_query else None)
        context['searched_phone'] = phone_query

        customer_card = None
        if phone_query:
            digits = "".join(c for c in phone_query if c.isdigit())
            lookup_q = Q(card_number__iexact=phone_query)
            if digits:
                lookup_q |= Q(phone_number__icontains=digits) | Q(card_number__icontains=digits)
            customer_card = CustomerStampCard.objects.filter(lookup_q).first()
            if customer_card:
                context['customer_card'] = customer_card
                context['card_found'] = True
                context['next_milestone'] = customer_card.get_next_reward()
                context['latest_redemption'] = customer_card.redemptions.filter(
                    cycle_number=max(1, customer_card.cards_completed)
                ).first()
                wa_claim_text = (
                    f"Hello {settings.site_name} Concierge! ✦\n"
                    f"I am checking my Privilege Stamp Card.\n"
                    f"Name: {customer_card.customer_name}\n"
                    f"Member ID: {customer_card.card_number}\n"
                    f"Progress: {min(customer_card.current_stamps, 5)}/5 Stamps"
                )
                context['stamp_claim_whatsapp_url'] = f"https://wa.me/{clean_num}?text={urllib.parse.quote(wa_claim_text)}"
            else:
                context['card_not_found'] = True

        if not customer_card:
            default_wa_text = f"Hello {settings.site_name}! I would like to register for the Mithila Sutra Privilege Stamp Card."
            context['stamp_claim_whatsapp_url'] = f"https://wa.me/{clean_num}?text={urllib.parse.quote(default_wa_text)}"

        return context


class ContactView(View):
    template_name = 'store/contact.html'

    def get(self, request):
        form = ContactInquiryForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request):
        form = ContactInquiryForm(request.POST)
        if form.is_valid():
            inquiry = form.save()
            messages.success(
                request,
                "Thank you! Your inquiry has been submitted. Our concierge will be in touch shortly."
            )
            # Optional direct WhatsApp redirect prefilled with this inquiry
            settings = SiteSettings.load()
            clean_num = settings.clean_whatsapp_number()
            wa_text = f"Hello {settings.site_name}, I am {inquiry.name}. Regarding: {inquiry.subject} - {inquiry.message}"
            import urllib.parse
            encoded_wa = urllib.parse.quote(wa_text)
            whatsapp_direct = f"https://wa.me/{clean_num}?text={encoded_wa}"
            
            return render(request, self.template_name, {
                'form': ContactInquiryForm(),
                'inquiry_submitted': True,
                'submitted_inquiry': inquiry,
                'whatsapp_direct_link': whatsapp_direct
            })
        
        return render(request, self.template_name, {'form': form})


def health_check(request):
    """Real health check endpoint verifying database connectivity for Render."""
    from django.db import connection
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        return JsonResponse({"status": "healthy", "database": "connected"}, status=200)
    except Exception as exc:
        return JsonResponse({"status": "unhealthy", "error": str(exc)}, status=503)


def search_suggestions_api(request):
    """
    Fast JSON API for live search bar suggestions with fuzzy typo tolerance.
    """
    q = request.GET.get('q', '').strip()
    if len(q) < 2:
        return JsonResponse({'results': []})

    import difflib
    # 1. Exact / substring matches
    direct_matches = list(Product.objects.filter(
        Q(name__icontains=q) | Q(category__name__icontains=q) | Q(short_description__icontains=q),
        is_active=True
    ).select_related('category').prefetch_related('images')[:6])

    # 2. Fuzzy match augmentation for typos
    if len(direct_matches) < 5:
        q_lower = q.lower()
        direct_ids = {p.id for p in direct_matches}
        other_products = Product.objects.filter(is_active=True).exclude(id__in=direct_ids).select_related('category').prefetch_related('images')
        
        fuzzy_scored = []
        for p in other_products:
            p_name = p.name.lower()
            cat_name = p.category.name.lower() if p.category else ''
            ratio = max(
                difflib.SequenceMatcher(None, q_lower, p_name).ratio(),
                difflib.SequenceMatcher(None, q_lower, cat_name).ratio() if cat_name else 0
            )
            words = p_name.split() + cat_name.split()
            close_words = difflib.get_close_matches(q_lower, words, n=1, cutoff=0.68)
            score = max(ratio, 0.75 if close_words else 0)
            if score >= 0.45:
                fuzzy_scored.append((p, score))
        
        fuzzy_scored.sort(key=lambda x: x[1], reverse=True)
        for p, _ in fuzzy_scored[:(5 - len(direct_matches))]:
            direct_matches.append(p)

    settings = SiteSettings.load()
    results = []
    for p in direct_matches[:6]:
        img_url = p.primary_image.image.url if p.primary_image and p.primary_image.image else ''
        price_str = f"{settings.currency_symbol} {p.price:,.2f}" if p.price else 'Inquire'
        results.append({
            'name': p.name,
            'url': p.get_absolute_url(),
            'category': p.category.name if p.category else 'Artisan',
            'price': price_str,
            'image': img_url,
        })

    return JsonResponse({'results': results})


# ==============================================================================
# STAFF DASHBOARD VIEWS
# ==============================================================================

class DashboardLoginView(View):
    template_name = 'dashboard/login.html'

    def get(self, request):
        if request.user.is_authenticated and request.user.is_staff:
            return redirect('dashboard_home')
        form = AuthenticationForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request):
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if user.is_staff or user.is_superuser:
                login(request, user)
                messages.success(request, f"Welcome back, {user.username}!")
                next_url = request.GET.get('next') or 'dashboard_home'
                return redirect(next_url)
            else:
                messages.error(request, "Access restricted: Staff privileges are required to access this dashboard.")
        else:
            messages.error(request, "Invalid username or password.")
        return render(request, self.template_name, {'form': form})


def dashboard_logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out of the staff dashboard.")
    return redirect('home')


@staff_required
def dashboard_home(request):
    """
    Main overview dashboard with store health indicators, product counts, and recent records.
    """
    total_products = Product.objects.count()
    active_products = Product.objects.filter(is_active=True).count()
    in_stock_products = Product.objects.filter(stock_status='in_stock').count()
    total_categories = Category.objects.count()
    total_inquiries = ContactInquiry.objects.count()
    unread_inquiries = ContactInquiry.objects.filter(is_read=False).count()

    recent_products = Product.objects.select_related('category').prefetch_related('images').order_by('-created_at')[:6]
    recent_inquiries = ContactInquiry.objects.order_by('-created_at')[:5]
    total_patrons = CustomerStampCard.objects.count()
    recent_cards = CustomerStampCard.objects.order_by('-updated_at')[:4]

    context = {
        'total_products': total_products,
        'active_products': active_products,
        'in_stock_products': in_stock_products,
        'total_categories': total_categories,
        'total_inquiries': total_inquiries,
        'unread_inquiries': unread_inquiries,
        'recent_products': recent_products,
        'recent_inquiries': recent_inquiries,
        'total_patrons': total_patrons,
        'recent_cards': recent_cards,
        'active_tab': 'overview',
    }
    return render(request, 'dashboard/overview.html', context)


# ------------------------------------------------------------------------------
# Category Management
# ------------------------------------------------------------------------------

@staff_required
def dashboard_category_list(request):
    categories = Category.objects.annotate(total_products_count=Count('products')).order_by('order', 'name')
    return render(request, 'dashboard/category_list.html', {
        'categories': categories,
        'active_tab': 'categories',
    })


@staff_required
def dashboard_category_create(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST, request.FILES)
        if form.is_valid():
            category = form.save()
            messages.success(request, f"Category '{category.name}' created successfully.")
            return redirect('dashboard_category_list')
    else:
        form = CategoryForm()

    return render(request, 'dashboard/category_form.html', {
        'form': form,
        'title': 'Create New Category',
        'active_tab': 'categories',
    })


@staff_required
def dashboard_category_edit(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        form = CategoryForm(request.POST, request.FILES, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, f"Category '{category.name}' updated successfully.")
            return redirect('dashboard_category_list')
    else:
        form = CategoryForm(instance=category)

    return render(request, 'dashboard/category_form.html', {
        'form': form,
        'category': category,
        'title': f"Edit Category: {category.name}",
        'active_tab': 'categories',
    })


@staff_required
def dashboard_category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        name = category.name
        category.delete()
        messages.success(request, f"Category '{name}' deleted successfully.")
        return redirect('dashboard_category_list')

    return render(request, 'dashboard/confirm_delete.html', {
        'object': category,
        'type': 'Category',
        'cancel_url': reverse('dashboard_category_list'),
        'active_tab': 'categories',
    })


# ------------------------------------------------------------------------------
# Product Management
# ------------------------------------------------------------------------------

@staff_required
def dashboard_product_list(request):
    queryset = Product.objects.select_related('category').prefetch_related('images')

    # Search & filters
    q = request.GET.get('q', '').strip()
    if q:
        queryset = queryset.filter(
            Q(name__icontains=q) | Q(sku__icontains=q) | Q(category__name__icontains=q)
        )

    category_id = request.GET.get('category', '').strip()
    if category_id:
        queryset = queryset.filter(category_id=category_id)

    stock = request.GET.get('stock', '').strip()
    if stock:
        queryset = queryset.filter(stock_status=stock)

    status = request.GET.get('status', '').strip()
    if status == 'active':
        queryset = queryset.filter(is_active=True)
    elif status == 'inactive':
        queryset = queryset.filter(is_active=False)

    queryset = queryset.order_by('-created_at')

    paginator = Paginator(queryset, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = Category.objects.all().order_by('name')

    return render(request, 'dashboard/product_list.html', {
        'products': page_obj,
        'page_obj': page_obj,
        'categories': categories,
        'current_q': q,
        'current_category': category_id,
        'current_stock': stock,
        'current_status': status,
        'active_tab': 'products',
    })


@staff_required
def dashboard_product_create(request):
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save()

            # Handle additional uploaded images
            images = request.FILES.getlist('additional_images')
            for index, img in enumerate(images):
                ProductImage.objects.create(
                    product=product,
                    image=img,
                    is_primary=(index == 0),
                    order=index
                )

            messages.success(request, f"Product '{product.name}' created with {len(images)} images.")
            return redirect('dashboard_product_edit', pk=product.pk)
    else:
        form = ProductForm()

    return render(request, 'dashboard/product_form.html', {
        'form': form,
        'title': 'Add New Product',
        'active_tab': 'products',
    })


@staff_required
def dashboard_product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()

            # Handle new uploaded images
            new_images = request.FILES.getlist('additional_images')
            if new_images:
                has_existing = product.images.exists()
                for i, img in enumerate(new_images):
                    ProductImage.objects.create(
                        product=product,
                        image=img,
                        is_primary=(not has_existing and i == 0),
                        order=product.images.count() + i
                    )

            messages.success(request, f"Product '{product.name}' updated successfully.")
            return redirect('dashboard_product_edit', pk=product.pk)
    else:
        form = ProductForm(instance=product)

    images = product.images.all().order_by('-is_primary', 'order', 'id')

    return render(request, 'dashboard/product_form.html', {
        'form': form,
        'product': product,
        'images': images,
        'title': f"Edit Product: {product.name}",
        'active_tab': 'products',
    })


@staff_required
def dashboard_product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        name = product.name
        product.delete()
        messages.success(request, f"Product '{name}' was permanently deleted.")
        return redirect('dashboard_product_list')

    return render(request, 'dashboard/confirm_delete.html', {
        'object': product,
        'type': 'Product',
        'cancel_url': reverse('dashboard_product_list'),
        'active_tab': 'products',
    })


@staff_required
def dashboard_product_image_delete(request, pk):
    image = get_object_or_404(ProductImage, pk=pk)
    product_pk = image.product.pk
    was_primary = image.is_primary
    image.delete()

    # If the primary image was deleted, make the first remaining image primary
    if was_primary:
        next_img = ProductImage.objects.filter(product_id=product_pk).first()
        if next_img:
            next_img.is_primary = True
            next_img.save()

    messages.success(request, "Image deleted.")
    return redirect('dashboard_product_edit', pk=product_pk)


@staff_required
def dashboard_product_image_set_primary(request, pk):
    image = get_object_or_404(ProductImage, pk=pk)
    product_pk = image.product.pk
    ProductImage.objects.filter(product_id=product_pk).update(is_primary=False)
    image.is_primary = True
    image.save()
    messages.success(request, "Primary display image updated.")
    return redirect('dashboard_product_edit', pk=product_pk)


# ------------------------------------------------------------------------------
# Site Settings & Contact Configuration
# ------------------------------------------------------------------------------

@staff_required
def dashboard_settings(request):
    settings_obj = SiteSettings.load()
    if request.method == 'POST':
        form = SiteSettingsForm(request.POST, request.FILES, instance=settings_obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Store settings and WhatsApp configuration updated.")
            return redirect('dashboard_settings')
    else:
        form = SiteSettingsForm(instance=settings_obj)

    return render(request, 'dashboard/settings_form.html', {
        'form': form,
        'settings_obj': settings_obj,
        'active_tab': 'settings',
    })


# ------------------------------------------------------------------------------
# Inquiries Management
# ------------------------------------------------------------------------------

@staff_required
def dashboard_inquiries_list(request):
    inquiries = ContactInquiry.objects.select_related('product').order_by('-created_at')
    
    # Filter read/unread
    status = request.GET.get('status')
    if status == 'unread':
        inquiries = inquiries.filter(is_read=False)
    elif status == 'read':
        inquiries = inquiries.filter(is_read=True)

    paginator = Paginator(inquiries, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'dashboard/inquiries_list.html', {
        'inquiries': page_obj,
        'page_obj': page_obj,
        'current_status': status,
        'active_tab': 'inquiries',
    })


@staff_required
def dashboard_inquiry_toggle_read(request, pk):
    inquiry = get_object_or_404(ContactInquiry, pk=pk)
    inquiry.is_read = not inquiry.is_read
    inquiry.save()
    status_label = "read" if inquiry.is_read else "unread"
    messages.success(request, f"Inquiry marked as {status_label}.")
    return redirect('dashboard_inquiries_list')


@staff_required
def dashboard_inquiry_delete(request, pk):
    inquiry = get_object_or_404(ContactInquiry, pk=pk)
    if request.method == 'POST':
        inquiry.delete()
        messages.success(request, "Inquiry removed.")
        return redirect('dashboard_inquiries_list')

    return render(request, 'dashboard/confirm_delete.html', {
        'object': inquiry,
        'type': 'Contact Inquiry',
        'cancel_url': reverse('dashboard_inquiries_list'),
        'active_tab': 'inquiries',
    })


# ------------------------------------------------------------------------------
# Customer Stamp Cards Management (Executive Dashboard)
# ------------------------------------------------------------------------------

@staff_required
def dashboard_stamp_cards(request):
    """
    Staff dashboard: manage patron stamp cards, search by name or phone,
    quickly increment/decrement stamps, and trigger WhatsApp notifications.
    """
    cards = CustomerStampCard.objects.all().order_by('-updated_at')

    # Search query
    q = request.GET.get('q', '').strip()
    if q:
        cards = cards.filter(
            Q(customer_name__icontains=q) |
            Q(phone_number__icontains=q) |
            Q(card_number__icontains=q) |
            Q(notes__icontains=q)
        )

    # Status filter
    status = request.GET.get('status', '').strip()
    if status in ['active', 'completed', 'vip', 'paused']:
        cards = cards.filter(status=status)

    # Overview Metrics
    total_cards = CustomerStampCard.objects.count()
    vip_cards = CustomerStampCard.objects.filter(status='vip').count()
    verified_reviews = CustomerStampCard.objects.filter(google_review_verified=True).count()
    from django.db.models import Sum
    total_stamps_sum = CustomerStampCard.objects.aggregate(total=Sum('current_stamps'))['total'] or 0

    paginator = Paginator(cards, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'dashboard/stamp_cards_list.html', {
        'cards': page_obj,
        'page_obj': page_obj,
        'search_query': q,
        'current_status': status,
        'total_cards': total_cards,
        'vip_cards': vip_cards,
        'verified_reviews': verified_reviews,
        'total_stamps_sum': total_stamps_sum,
        'active_tab': 'stamp_cards',
    })


@staff_required
def dashboard_stamp_card_create(request):
    """
    Register a new patron for a digital stamp card.
    """
    if request.method == 'POST':
        form = CustomerStampCardForm(request.POST)
        if form.is_valid():
            card = form.save()
            messages.success(request, f"Privilege Stamp Card created for {card.customer_name} ({card.card_number}).")
            return redirect('dashboard_stamp_cards')
    else:
        form = CustomerStampCardForm(initial={'current_stamps': 1})

    return render(request, 'dashboard/stamp_card_form.html', {
        'form': form,
        'is_new': True,
        'active_tab': 'stamp_cards',
    })


@staff_required
def dashboard_stamp_card_edit(request, pk):
    """
    Edit patron details, adjust stamps, view redemption history, and log redemptions.
    """
    card = get_object_or_404(CustomerStampCard, pk=pk)
    redemptions = card.redemptions.select_related('reward').order_by('-redeemed_at')
    
    if request.method == 'POST':
        # Check if this is a redemption form or card update
        if 'redeem_reward' in request.POST:
            redemption_form = StampRedemptionForm(request.POST)
            if redemption_form.is_valid():
                redemption = redemption_form.save(commit=False)
                redemption.card = card
                redemption.save()
                messages.success(request, f"Reward '{redemption.reward.title}' recorded as claimed for {card.customer_name}.")
                return redirect('dashboard_stamp_card_edit', pk=card.pk)
        else:
            form = CustomerStampCardForm(request.POST, instance=card)
            if form.is_valid():
                card = form.save()
                messages.success(request, f"Stamp card for {card.customer_name} updated successfully.")
                return redirect('dashboard_stamp_cards')
    else:
        form = CustomerStampCardForm(instance=card)
        redemption_form = StampRedemptionForm()

    return render(request, 'dashboard/stamp_card_form.html', {
        'form': form,
        'card': card,
        'redemptions': redemptions,
        'redemption_form': redemption_form,
        'is_new': False,
        'active_tab': 'stamp_cards',
    })


@staff_required
def dashboard_stamp_card_adjust(request, pk):
    """
    One-click staff action to increment or decrement stamps.
    """
    if request.method != 'POST':
        return HttpResponseRedirect(reverse('dashboard_stamp_cards'))

    card = get_object_or_404(CustomerStampCard, pk=pk)
    action = request.POST.get('action')
    note = request.POST.get('note', '').strip()

    if action == 'increment':
        from django.db import transaction
        with transaction.atomic():
            card.add_stamp(1, staff_note=note or f"Added +1 stamp by {request.user.username}.")
            StampAuditLog.objects.create(
                card=card,
                action='issue',
                stamps_delta=1,
                stamps_after=card.current_stamps,
                reason=note or "Quick stamp issuance from Customer Management",
                staff_user=request.user,
            )
        messages.success(request, f"★ Added 1 stamp to {card.customer_name}! Current total: {card.current_stamps}/5.")
    elif action == 'decrement':
        from django.db import transaction
        with transaction.atomic():
            card.remove_stamp(1)
            StampAuditLog.objects.create(
                card=card,
                action='correct',
                stamps_delta=-1,
                stamps_after=card.current_stamps,
                reason=note or "Quick stamp correction from Customer Management",
                staff_user=request.user,
            )
        messages.info(request, f"Subtracted 1 stamp from {card.customer_name}. Current total: {card.current_stamps}/5.")

    # Redirect back to referring page or cards list
    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER') or reverse('dashboard_stamp_cards')
    return HttpResponseRedirect(next_url)


@staff_required
def dashboard_stamp_card_delete(request, pk):
    card = get_object_or_404(CustomerStampCard, pk=pk)
    if request.method == 'POST':
        card.delete()
        messages.success(request, f"Stamp card for {card.customer_name} removed.")
        return redirect('dashboard_stamp_cards')

    return render(request, 'dashboard/confirm_delete.html', {
        'object': card,
        'type': 'Customer Stamp Card',
        'cancel_url': reverse('dashboard_stamp_cards'),
        'active_tab': 'stamp_cards',
    })


# ------------------------------------------------------------------------------
# Milestone Rewards Management (All Rewards Editable by Admin)
# ------------------------------------------------------------------------------

@staff_required
def dashboard_stamp_rewards(request):
    """
    Staff dashboard: list all 10 (or custom) milestone rewards.
    Admin can edit every reward, title, icon, value in NPR, and description.
    """
    rewards = StampReward.objects.all().order_by('stamp_number', 'order')
    total_rewards = rewards.count()
    milestone_rewards_count = rewards.filter(is_milestone_reward=True).count()

    return render(request, 'dashboard/stamp_rewards_list.html', {
        'rewards': rewards,
        'total_rewards': total_rewards,
        'milestone_rewards_count': milestone_rewards_count,
        'active_tab': 'stamp_rewards',
    })


@staff_required
def dashboard_stamp_reward_create(request):
    """
    Add a new milestone reward.
    """
    if request.method == 'POST':
        form = StampRewardForm(request.POST)
        if form.is_valid():
            reward = form.save()
            messages.success(request, f"Milestone reward Stamp {reward.stamp_number} ('{reward.title}') created!")
            return redirect('dashboard_stamp_rewards')
    else:
        # Default to next available stamp number
        next_stamp = (StampReward.objects.order_by('-stamp_number').first().stamp_number + 1) if StampReward.objects.exists() else 1
        form = StampRewardForm(initial={'stamp_number': next_stamp, 'is_active': True})

    return render(request, 'dashboard/stamp_reward_form.html', {
        'form': form,
        'is_new': True,
        'active_tab': 'stamp_rewards',
    })


@staff_required
def dashboard_stamp_reward_edit(request, pk):
    """
    Edit any milestone reward — title, subtitle, icon, value in NPR, description, badge text.
    """
    reward = get_object_or_404(StampReward, pk=pk)

    if request.method == 'POST':
        form = StampRewardForm(request.POST, instance=reward)
        if form.is_valid():
            reward = form.save()
            messages.success(request, f"Stamp {reward.stamp_number} ('{reward.title}') updated successfully.")
            return redirect('dashboard_stamp_rewards')
    else:
        form = StampRewardForm(instance=reward)

    return render(request, 'dashboard/stamp_reward_form.html', {
        'form': form,
        'reward': reward,
        'is_new': False,
        'active_tab': 'stamp_rewards',
    })


@staff_required
def dashboard_stamp_reward_delete(request, pk):
    reward = get_object_or_404(StampReward, pk=pk)
    if request.method == 'POST':
        reward.delete()
        messages.success(request, f"Stamp {reward.stamp_number} reward deleted.")
        return redirect('dashboard_stamp_rewards')

    return render(request, 'dashboard/confirm_delete.html', {
        'object': reward,
        'type': 'Stamp Reward Milestone',
        'cancel_url': reverse('dashboard_stamp_rewards'),
        'active_tab': 'stamp_rewards',
    })
