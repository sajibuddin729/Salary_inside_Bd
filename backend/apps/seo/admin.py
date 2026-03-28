"""
SEO admin configuration.
"""

from django.contrib import admin
from .models import PageMeta, SitemapEntry


@admin.register(PageMeta)
class PageMetaAdmin(admin.ModelAdmin):
    """Page meta admin."""
    
    list_display = ('page_type', 'title', 'index', 'follow')
    list_filter = ('page_type', 'index', 'follow')
    
    fieldsets = (
        ('Page Info', {'fields': ('page_type', 'schema_type')}),
        ('Meta Tags', {'fields': ('title', 'description', 'keywords')}),
        ('Open Graph', {'fields': ('og_title', 'og_description', 'og_image')}),
        ('Twitter', {'fields': ('twitter_title', 'twitter_description')}),
        ('Robots', {'fields': ('index', 'follow')}),
        ('Structured Data', {'fields': ('schema_json',), 'classes': ('collapse',)}),
    )


@admin.register(SitemapEntry)
class SitemapEntryAdmin(admin.ModelAdmin):
    """Sitemap entry admin."""
    
    list_display = ('url', 'priority', 'change_frequency', 'is_active', 'last_modified')
    list_filter = ('priority', 'change_frequency', 'is_active')
    search_fields = ('url',)
    readonly_fields = ('last_modified',)
