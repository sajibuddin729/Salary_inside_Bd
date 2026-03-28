"""
URL Configuration for Salary Insight BD.
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.sitemaps.views import sitemap
from apps.seo.views import SalarySitemap, CompanySitemap, StaticSitemap
from apps.salaries.health import health_check

sitemaps = {
    'salary': SalarySitemap,
    'company': CompanySitemap,
    'static': StaticSitemap,
}

urlpatterns = [
    path('admin/', admin.site.urls),
    path('panel/', include('apps.dashboard.urls')),  # Custom admin dashboard
    path('health/', health_check, name='health_check'),
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='django.contrib.sitemaps.views.sitemap'),
    path('robots.txt', include('apps.seo.urls')),
    path('', include('apps.salaries.urls')),
    path('api/', include('apps.salaries.api_urls')),
    path('accounts/', include('apps.users.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# Admin customization
admin.site.site_header = "Salary Insight BD Admin"
admin.site.site_title = "Admin Dashboard"
