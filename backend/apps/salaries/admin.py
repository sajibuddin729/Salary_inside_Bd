"""
Salary admin configuration.
"""

from django.contrib import admin
from .models import SalaryReport, SalaryStatistic


@admin.register(SalaryReport)
class SalaryReportAdmin(admin.ModelAdmin):
    """Salary report admin."""
    
    list_display = ('job_title', 'company', 'salary_monthly', 'experience_level', 'verified', 'is_flagged', 'created_at')
    list_filter = ('verified', 'is_flagged', 'experience_level', 'location', 'created_at')
    search_fields = ('job_title', 'company__name', 'submission_ip')
    readonly_fields = ('created_at', 'updated_at', 'salary_annual', 'submission_ip')
    
    fieldsets = (
        ('Job Info', {'fields': ('company', 'job_title', 'job_title_slug')}),
        ('Salary', {'fields': ('salary_monthly', 'salary_annual')}),
        ('Details', {'fields': ('experience_level', 'location')}),
        ('Submission', {'fields': ('user', 'is_anonymous', 'submission_ip')}),
        ('Quality', {'fields': ('verified', 'is_flagged', 'helpful_count')}),
        ('Metadata', {'fields': ('created_at', 'updated_at')}),
    )
    
    actions = ['verify_reports', 'unverify_reports']
    
    def verify_reports(self, request, queryset):
        queryset.update(verified=True)
    verify_reports.short_description = "Mark selected as verified"
    
    def unverify_reports(self, request, queryset):
        queryset.update(verified=False)
    unverify_reports.short_description = "Mark selected as unverified"


@admin.register(SalaryStatistic)
class SalaryStatisticAdmin(admin.ModelAdmin):
    """Salary statistic admin."""
    
    list_display = ('job_title', 'company', 'average_salary', 'count', 'updated_at')
    list_filter = ('updated_at',)
    search_fields = ('job_title', 'company__name')
    readonly_fields = ('updated_at',)
    
    def has_add_permission(self, request):
        return False
