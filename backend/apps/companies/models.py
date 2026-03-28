"""
Company models with slug support for SEO + Advertising.
"""

from django.db import models
from django.utils.text import slugify
from django.utils import timezone
import uuid


class Company(models.Model):
    """Company information."""
    
    INDUSTRY_CHOICES = [
        ('tech', 'Technology'),
        ('finance', 'Finance'),
        ('healthcare', 'Healthcare'),
        ('retail', 'Retail'),
        ('manufacturing', 'Manufacturing'),
        ('telecom', 'Telecom'),
        ('media', 'Media & Entertainment'),
        ('education', 'Education'),
        ('government', 'Government'),
        ('ngo', 'NGO'),
        ('other', 'Other'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, unique=True, db_index=True)
    slug = models.SlugField(unique=True, db_index=True)
    
    industry = models.CharField(max_length=20, choices=INDUSTRY_CHOICES, db_index=True)
    description = models.TextField(blank=True)
    logo = models.ImageField(upload_to='company_logos/', null=True, blank=True)
    
    # Company details
    website = models.URLField(blank=True)
    established_year = models.IntegerField(null=True, blank=True)
    employee_count = models.CharField(
        max_length=50,
        blank=True,
        help_text='e.g., "100-500"'
    )
    
    # Sponsored / Advertising
    is_sponsored = models.BooleanField(default=False, db_index=True)
    sponsored_until = models.DateTimeField(null=True, blank=True)
    color = models.CharField(max_length=7, default='#e63946', help_text='Brand hex color')

    # Metadata
    verified = models.BooleanField(default=False)
    report_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'companies'
        indexes = [
            models.Index(fields=['slug']),
            models.Index(fields=['industry']),
            models.Index(fields=['created_at']),
        ]
        ordering = ['-created_at']
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
    
    def get_absolute_url(self):
        return f'/companies/{self.slug}/'

    @property
    def is_currently_sponsored(self):
        if not self.is_sponsored:
            return False
        if self.sponsored_until and self.sponsored_until < timezone.now():
            return False
        return True


class AdSlot(models.Model):
    """Banner advertisement slots."""

    SLOT_CHOICES = [
        ('homepage_top', 'Homepage Top Banner'),
        ('homepage_sidebar', 'Homepage Sidebar'),
        ('results_sidebar', 'Results Page Sidebar'),
        ('company_sidebar', 'Company Page Sidebar'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    slot = models.CharField(max_length=30, choices=SLOT_CHOICES, db_index=True)
    brand_name = models.CharField(max_length=255)
    image = models.ImageField(upload_to='ads/', null=True, blank=True)
    video_file = models.FileField(upload_to='ads/videos/', null=True, blank=True)
    video_url = models.URLField(blank=True, help_text='External video URL (e.g. YouTube/Vimeo)')
    link_url = models.URLField()
    alt_text = models.CharField(max_length=255, blank=True)
    cta_text = models.CharField(max_length=50, default='Learn More')
    bg_color = models.CharField(max_length=7, default='#e63946')

    # Scheduling
    is_active = models.BooleanField(default=True, db_index=True)
    active_from = models.DateTimeField(default=timezone.now)
    active_until = models.DateTimeField(null=True, blank=True)

    # Analytics
    impression_count = models.IntegerField(default=0)
    click_count = models.IntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'ad_slots'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.brand_name} — {self.slot}"

    @property
    def is_currently_active(self):
        now = timezone.now()
        if not self.is_active:
            return False
        if self.active_until and self.active_until < now:
            return False
        return True
