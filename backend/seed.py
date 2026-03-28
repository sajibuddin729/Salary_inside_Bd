#!/usr/bin/env python
"""
Seed script — creates sample companies, salary reports, and ad slots for development.
Run: python seed.py
"""
import os
import sys
import django
from datetime import timedelta

BASE_DIR = __file__.replace('seed.py', '')
sys.path.insert(0, BASE_DIR.rstrip('/'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.utils import timezone
from apps.companies.models import Company, AdSlot
from apps.salaries.models import SalaryReport

COMPANIES = [
    {'name': 'Grameenphone', 'industry': 'telecom', 'color': '#00823b'},
    {'name': 'bKash', 'industry': 'finance', 'color': '#e2136e'},
    {'name': 'BRAC', 'industry': 'ngo', 'color': '#e63946'},
    {'name': 'BRAC Bank', 'industry': 'finance', 'color': '#c41230'},
    {'name': 'Robi', 'industry': 'telecom', 'color': '#e63946'},
    {'name': 'Pathao', 'industry': 'tech', 'color': '#1b4332'},
    {'name': 'Shohoz', 'industry': 'tech', 'color': '#2d6a4f'},
    {'name': 'Chaldal', 'industry': 'retail', 'color': '#40916c'},
    {'name': 'Brain Station 23', 'industry': 'tech', 'color': '#1d4e89'},
    {'name': 'IQVIA', 'industry': 'healthcare', 'color': '#6a0572'},
]

SALARIES = [
    ('Software Engineer', '3-5', 'dhaka', 95000),
    ('Senior Software Engineer', '7-10', 'dhaka', 165000),
    ('Product Manager', '5-7', 'dhaka', 120000),
    ('Data Analyst', '2-3', 'dhaka', 60000),
    ('QA Engineer', '2-3', 'dhaka', 55000),
]

print("Creating companies...")
for c in COMPANIES:
    obj, created = Company.objects.get_or_create(
        name=c['name'],
        defaults={'industry': c['industry'], 'color': c['color'], 'verified': True}
    )
    if created: print(f"  ✓ {obj.name}")

companies = list(Company.objects.filter(verified=True))

print("\nCreating salary reports...")
created_count = 0
for job_title, exp, loc, salary in SALARIES:
    for company in companies[:5]:
        _, created = SalaryReport.objects.get_or_create(
            company=company, job_title=job_title, experience_level=exp, location=loc,
            defaults={'salary_monthly': salary + (hash(company.name) % 10000), 'is_anonymous': True, 'verified': True}
        )
        if created: created_count += 1
print(f"  ✓ Created {created_count} reports")

print("\nCreating advertising slots...")
AD_SLOTS = [
    # Homepage ads
    ('homepage_top', 'Brain Station 23', '#1d4e89', 'https://brainstation-23.com', 'Join Our Team'),
    ('homepage_top', 'BDJobs Premium', '#e63946', 'https://bdjobs.com', 'Find Jobs Now'),
    ('homepage_sidebar', 'Grameenphone Careers', '#00823b', 'https://grameenphone.com/careers', 'Apply Now'),
    ('homepage_sidebar', 'bKash Hiring', '#e2136e', 'https://bkash.com', 'Join bKash'),
    
    # Results page ads
    ('results_sidebar', 'LinkedIn Premium', '#0077b5', 'https://linkedin.com/premium', 'Get Premium'),
    ('results_sidebar', 'Indeed BD', '#2164f3', 'https://indeed.com/bd', 'Search Jobs'),
    
    # Company page ads  
    ('company_sidebar', 'Pathao Careers', '#1b4332', 'https://pathao.com/careers', 'Join Pathao'),
    ('company_sidebar', 'Robi Axiata Jobs', '#e63946', 'https://robi.com.bd', 'Explore Roles'),
]

for slot, brand, color, url, cta in AD_SLOTS:
    AdSlot.objects.get_or_create(
        slot=slot, brand_name=brand,
        defaults={
            'bg_color': color, 
            'link_url': url, 
            'cta_text': cta,
            'is_active': True, 
            'active_from': timezone.now() - timedelta(days=1)
        }
    )
print("  ✓ Created ad slots")

# Update counts
for company in companies:
    company.report_count = SalaryReport.objects.filter(company=company, verified=True).count()
    company.save()

print("\nSeed complete!")
