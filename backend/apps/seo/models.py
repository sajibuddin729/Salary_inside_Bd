"""
SEO-related models for meta tags and structured data.
"""

from django.db import models
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.utils.text import slugify


class PageMeta(models.Model):
    """Meta tags and SEO data for pages."""
    
    PAGE_TYPES = [
        ('home', 'Home'),
        ('company', 'Company Profile'),
        ('job_title', 'Job Title'),
        ('search', 'Search Results'),
        ('static', 'Static Page'),
    ]
    
    page_type = models.CharField(max_length=20, choices=PAGE_TYPES, unique=True, db_index=True)
    
    # Meta tags
    title = models.CharField(max_length=60)
    description = models.CharField(max_length=160)
    keywords = models.CharField(max_length=200, blank=True)
    
    # Open Graph
    og_title = models.CharField(max_length=100, blank=True)
    og_description = models.CharField(max_length=200, blank=True)
    og_image = models.ImageField(upload_to='og_images/', null=True, blank=True)
    
    # Twitter Card
    twitter_title = models.CharField(max_length=100, blank=True)
    twitter_description = models.CharField(max_length=200, blank=True)
    
    # Robots
    index = models.BooleanField(default=True)
    follow = models.BooleanField(default=True)
    
    # Schema.org structured data
    schema_type = models.CharField(
        max_length=50,
        default='WebPage',
        help_text='e.g., Organization, BreadcrumbList'
    )
    schema_json = models.JSONField(default=dict, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'page_meta'
        verbose_name_plural = 'Page Meta'
    
    def __str__(self):
        return f"{self.page_type} - {self.title}"


class SitemapEntry(models.Model):
    """Dynamic sitemap entries."""
    
    PRIORITY_CHOICES = [
        ('0.1', '0.1'),
        ('0.3', '0.3'),
        ('0.5', '0.5'),
        ('0.7', '0.7'),
        ('0.9', '0.9'),
        ('1.0', '1.0'),
    ]
    
    FREQUENCY_CHOICES = [
        ('always', 'Always'),
        ('hourly', 'Hourly'),
        ('daily', 'Daily'),
        ('weekly', 'Weekly'),
        ('monthly', 'Monthly'),
        ('yearly', 'Yearly'),
        ('never', 'Never'),
    ]
    
    url = models.URLField(unique=True, db_index=True)
    priority = models.CharField(max_length=3, choices=PRIORITY_CHOICES, default='0.7')
    change_frequency = models.CharField(max_length=10, choices=FREQUENCY_CHOICES, default='weekly')
    
    # Content type for generic relations
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, null=True, blank=True)
    object_id = models.UUIDField(null=True, blank=True)
    content_object = GenericForeignKey('content_type', 'object_id')
    
    is_active = models.BooleanField(default=True)
    last_modified = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'sitemap_entries'
    
    def __str__(self):
        return self.url
