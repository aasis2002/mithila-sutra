import uuid
from urllib.parse import urlparse

from .models import PageViewEvent, Product


SKIP_PREFIXES = ('/admin/', '/dashboard/', '/static/', '/media/', '/health/', '/api/', '/favicon')
BOT_KEYWORDS = ('bot', 'crawler', 'spider', 'slurp', 'bingpreview', 'facebookexternalhit')


def detect_device_type(user_agent: str) -> str:
    ua = (user_agent or '').lower()
    if any(k in ua for k in ('ipad', 'tablet', 'kindle', 'playbook')):
        return 'tablet'
    if any(k in ua for k in ('mobi', 'android', 'iphone', 'ipod', 'blackberry', 'opera mini')):
        return 'mobile'
    return 'desktop'


def detect_traffic_source(request) -> str:
    utm = request.GET.get('utm_source', '').strip()
    if utm:
        return utm[:50].title()
    ref = request.META.get('HTTP_REFERER', '').strip()
    if not ref:
        return 'Direct'
    host = urlparse(ref).netloc.lower()
    current_host = request.get_host().split(':')[0].lower()
    if not host or current_host in host:
        return 'Direct'
    if 'google.' in host:
        return 'Google'
    if 'instagram.' in host or 'l.instagram' in host:
        return 'Instagram'
    if 'facebook.' in host or 'fb.' in host or 'l.facebook' in host:
        return 'Facebook'
    if 'tiktok.' in host:
        return 'TikTok'
    if 'whatsapp.' in host or 'wa.me' in host:
        return 'WhatsApp'
    if 'pinterest.' in host:
        return 'Pinterest'
    return 'Referral'


class AnalyticsTrackingMiddleware:
    """
    Privacy-conscious visitor and page view tracking middleware.
    Stores anonymous random visitor_id in a cookie (no raw IP addresses stored).
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path
        should_track = (
            request.method == 'GET'
            and not any(path.startswith(prefix) for prefix in SKIP_PREFIXES)
            and request.headers.get('X-Requested-With') != 'XMLHttpRequest'
        )

        ua = request.META.get('HTTP_USER_AGENT', '')
        if any(b in ua.lower() for b in BOT_KEYWORDS):
            should_track = False

        visitor_id = request.COOKIES.get('ms_vid')
        is_returning = bool(visitor_id and request.COOKIES.get('ms_seen') == '1')
        new_cookie_needed = False
        if not visitor_id:
            visitor_id = uuid.uuid4().hex
            new_cookie_needed = True

        request.analytics_visitor_id = visitor_id

        response = self.get_response(request)

        if should_track and response.status_code == 200:
            try:
                product = None
                if path.startswith('/products/') and len(path) > len('/products/'):
                    slug = path.strip('/').split('/')[-1]
                    product = Product.objects.filter(slug=slug, is_active=True).only('id').first()

                country = (
                    request.META.get('HTTP_CF_IPCOUNTRY')
                    or request.META.get('HTTP_X_COUNTRY')
                    or 'Nepal'
                )[:64]

                PageViewEvent.objects.create(
                    visitor_id=visitor_id,
                    is_returning=is_returning,
                    path=path[:255],
                    referrer=request.META.get('HTTP_REFERER', '')[:255],
                    traffic_source=detect_traffic_source(request),
                    utm_campaign=request.GET.get('utm_campaign', '')[:100],
                    device_type=detect_device_type(ua),
                    country=country,
                    product=product,
                )
            except Exception:
                # Never break public storefront rendering if analytics write fails
                pass

            if new_cookie_needed:
                response.set_cookie('ms_vid', visitor_id, max_age=60 * 60 * 24 * 365, httponly=True, samesite='Lax')
            if not is_returning:
                response.set_cookie('ms_seen', '1', max_age=60 * 60 * 24 * 365, httponly=True, samesite='Lax')

        return response
