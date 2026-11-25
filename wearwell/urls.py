"""
URL configuration for wearwell project.
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('catalog.urls')),
]

# Serve user uploaded media and static files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    if hasattr(settings, 'STATICFILES_DIRS') and settings.STATICFILES_DIRS:
        urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])

# Custom admin site headers
admin.site.site_header = "Mithila Sutra Administration"
admin.site.site_title = "Mithila Sutra Atelier Portal"
admin.site.index_title = "Brand Showcase, Collections & Concierge Control"
