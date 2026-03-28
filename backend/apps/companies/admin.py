"""
Companies admin with AdSlot management.
"""

from django.contrib import admin
from .models import Company, AdSlot


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ('name', 'industry', 'verified', 'is_sponsored', 'report_count', 'created_at')
    list_filter = ('verified', 'is_sponsored', 'industry')
    list_editable = ('verified', 'is_sponsored')
    search_fields = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('report_count', 'created_at', 'updated_at')
    fieldsets = (
        ('Basic Info', {'fields': ('name', 'slug', 'industry', 'description', 'logo', 'website', 'established_year', 'employee_count', 'color')}),
        ('Sponsorship', {'fields': ('verified', 'is_sponsored', 'sponsored_until')}),
        ('Stats', {'fields': ('report_count', 'created_at', 'updated_at')}),
    )


@admin.register(AdSlot)
class AdSlotAdmin(admin.ModelAdmin):
    list_display = ('brand_name', 'slot', 'is_active', 'media_preview', 'impression_count', 'click_count', 'active_until')
    list_filter = ('slot', 'is_active')
    list_editable = ('is_active',)
    search_fields = ('brand_name',)
    readonly_fields = ('media_preview', 'impression_count', 'click_count', 'created_at')

    fieldsets = (
        ('Basic Info', {'fields': ('brand_name', 'slot', 'link_url', 'cta_text', 'bg_color')}),
        ('Media', {
            'fields': ('image', 'video_file', 'video_url', 'media_preview'),
            'description': 'Upload an image OR a video'
        }),
        ('Scheduling', {'fields': ('is_active', 'active_from', 'active_until')}),
        ('Analytics (Read-only)', {'fields': ('impression_count', 'click_count', 'created_at')}),
    )

    def media_preview(self, obj):
        from django.utils.html import format_html
        if obj.image:
            return format_html('<img src="{}" style="width: 100px; height: auto;" />', obj.image.url)
        elif obj.video_file:
            return format_html('<video width="100" height="auto" muted><source src="{}"></video>', obj.video_file.url)
        elif obj.video_url:
            return format_html('<span style="color: blue;">URL Video</span>')
        return "No Media"
    media_preview.short_description = 'Preview'
