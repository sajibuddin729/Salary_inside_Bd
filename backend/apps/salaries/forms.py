"""
Salary forms — anonymous submission + advertise contact.
"""

from django import forms
from django.core.exceptions import ValidationError
from .models import SalaryReport
from apps.companies.models import Company


class SalaryReportForm(forms.ModelForm):
    """Anonymous salary submission form."""

    company_name = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={
            'class': 'w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-red-500',
            'placeholder': 'Type Company Name',
            'list': 'company-suggestions',
            'autocomplete': 'off',
        })
    )
    job_title = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={
            'class': 'w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-red-500',
            'placeholder': 'e.g., Software Engineer',
            'list': 'job-title-suggestions',
        })
    )
    experience_level = forms.ChoiceField(
        choices=[('', 'Experience Level')] + SalaryReport.EXPERIENCE_CHOICES,
        widget=forms.Select(attrs={
            'class': 'w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-red-500',
        })
    )
    location = forms.ChoiceField(
        choices=[('', 'Location')] + SalaryReport.LOCATION_CHOICES,
        widget=forms.Select(attrs={
            'class': 'w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-red-500',
        })
    )
    salary_monthly = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=1000,
        widget=forms.NumberInput(attrs={
            'class': 'w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-red-500',
            'placeholder': 'Monthly Salary (BDT)',
            'step': '500',
        })
    )

    class Meta:
        model = SalaryReport
        fields = ('job_title', 'experience_level', 'location', 'salary_monthly')

    def clean_salary_monthly(self):
        salary = self.cleaned_data.get('salary_monthly')
        if salary < 1000:
            raise ValidationError('Salary must be at least ৳1,000.')
        if salary > 10_000_000:
            raise ValidationError('Salary seems too high. Please verify.')
        return salary

    def clean_job_title(self):
        title = self.cleaned_data.get('job_title', '').strip()
        if len(title) < 3:
            raise ValidationError('Job title must be at least 3 characters.')
        return title

    def clean_experience_level(self):
        exp = self.cleaned_data.get('experience_level')
        valid = dict(SalaryReport.EXPERIENCE_CHOICES)
        if exp not in valid:
            raise ValidationError('Please select a valid experience level.')
        return exp

    def clean_location(self):
        loc = self.cleaned_data.get('location')
        valid = dict(SalaryReport.LOCATION_CHOICES)
        if loc not in valid:
            raise ValidationError('Please select a valid location.')
        return loc


class AdvertiseForm(forms.Form):
    """Form for brands to inquire about advertising."""

    company_name = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={
            'class': 'w-full border border-gray-300 rounded px-3 py-2 text-sm',
            'placeholder': 'Company / Brand Name',
        })
    )
    contact_email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'w-full border border-gray-300 rounded px-3 py-2 text-sm',
            'placeholder': 'Contact Email',
        })
    )
    contact_phone = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'w-full border border-gray-300 rounded px-3 py-2 text-sm',
            'placeholder': 'Phone Number (optional)',
        })
    )
    ad_type = forms.ChoiceField(
        choices=[
            ('sponsored_listing', 'Sponsored Company Listing'),
            ('banner_homepage', 'Homepage Banner Ad'),
            ('banner_results', 'Results Page Banner Ad'),
            ('banner_company', 'Company Page Banner Ad'),
        ],
        widget=forms.Select(attrs={
            'class': 'w-full border border-gray-300 rounded px-3 py-2 text-sm',
        })
    )
    budget = forms.ChoiceField(
        choices=[
            ('', 'Monthly Budget'),
            ('5000-10000', '৳5,000 – ৳10,000'),
            ('10000-25000', '৳10,000 – ৳25,000'),
            ('25000-50000', '৳25,000 – ৳50,000'),
            ('50000+', '৳50,000+'),
        ],
        widget=forms.Select(attrs={
            'class': 'w-full border border-gray-300 rounded px-3 py-2 text-sm',
        })
    )
    message = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'w-full border border-gray-300 rounded px-3 py-2 text-sm',
            'rows': 3,
            'placeholder': 'Additional notes (optional)',
        })
    )

    def save(self):
        """Log the inquiry (in a future version, save to DB or send email)."""
        import logging
        logger = logging.getLogger(__name__)
        logger.info(
            f"Ad inquiry from {self.cleaned_data['company_name']} "
            f"({self.cleaned_data['contact_email']}) — "
            f"{self.cleaned_data['ad_type']} @ {self.cleaned_data['budget']}"
        )
