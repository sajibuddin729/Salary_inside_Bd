"""
Salary data models with audit trails.
"""

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.text import slugify
from apps.users.models import User
from apps.companies.models import Company
import uuid


class SalaryReport(models.Model):
    """Salary data submission."""
    
    EXPERIENCE_CHOICES = [
        ('0-1', '0-1 Years'),
        ('1-2', '1-2 Years'),
        ('2-3', '2-3 Years'),
        ('3-5', '3-5 Years'),
        ('5-7', '5-7 Years'),
        ('7-10', '7-10 Years'),
        ('10+', '10+ Years'),
    ]
    
    LOCATION_CHOICES = [
        ('dhaka', 'Dhaka'),
        ('chittagong', 'Chittagong'),
        ('sylhet', 'Sylhet'),
        ('khulna', 'Khulna'),
        ('rajshahi', 'Rajshahi'),
        ('barisal', 'Barisal'),
        ('rangpur', 'Rangpur'),
        ('mymensingh', 'Mymensingh'),
        ('remote', 'Remote'),
        ('other', 'Other'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Company & Job info
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='salary_reports')
    job_title = models.CharField(max_length=255, db_index=True)
    job_title_slug = models.SlugField(db_index=True)
    
    # Salary info
    salary_monthly = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text='Monthly salary in BDT'
    )
    salary_annual = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text='Annual salary in BDT'
    )
    
    # Experience & Location
    experience_level = models.CharField(max_length=10, choices=EXPERIENCE_CHOICES, db_index=True)
    location = models.CharField(max_length=20, choices=LOCATION_CHOICES, db_index=True)
    
    # Anonymous submission tracking (no personal data stored)
    submission_ip = models.GenericIPAddressField(null=True, blank=True, help_text='For spam prevention only')
    is_anonymous = models.BooleanField(default=True)

    # Optional link to user (if registered, but most are anonymous)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='salary_reports')

    # Data quality
    verified = models.BooleanField(default=True, db_index=True)  # auto-verify after basic validation
    is_flagged = models.BooleanField(default=False, help_text='Flagged as possible spam/abnormal')
    helpful_count = models.IntegerField(default=0, validators=[MinValueValidator(0)])

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'salary_reports'
        indexes = [
            models.Index(fields=['company', 'created_at']),
            models.Index(fields=['job_title_slug']),
            models.Index(fields=['experience_level']),
            models.Index(fields=['location']),
            models.Index(fields=['verified', 'created_at']),
        ]
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.job_title} at {self.company} - {self.salary_monthly} BDT"
    
    def save(self, *args, **kwargs):
        self.job_title_slug = slugify(self.job_title)
        self.salary_annual = self.salary_monthly * 12
        super().save(*args, **kwargs)
    
    def get_salary_range_display(self):
        """Display salary range for charts."""
        monthly = float(self.salary_monthly)
        if monthly < 30000:
            return '0-30k'
        elif monthly < 60000:
            return '30-60k'
        elif monthly < 90000:
            return '60-90k'
        elif monthly < 120000:
            return '90-120k'
        else:
            return '120k+'


class SalaryStatistic(models.Model):
    """Cached salary statistics for performance."""
    
    company = models.OneToOneField(Company, on_delete=models.CASCADE, related_name='statistics')
    job_title = models.CharField(max_length=255, db_index=True)
    
    # Statistics
    average_salary = models.DecimalField(max_digits=10, decimal_places=2)
    min_salary = models.DecimalField(max_digits=10, decimal_places=2)
    max_salary = models.DecimalField(max_digits=10, decimal_places=2)
    median_salary = models.DecimalField(max_digits=10, decimal_places=2)
    count = models.IntegerField(default=0)
    
    # Updated
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'salary_statistics'
        unique_together = ('company', 'job_title')
    
    def __str__(self):
        return f"{self.job_title} at {self.company}"
