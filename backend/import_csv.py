#!/usr/bin/env python
"""
Import salary data from CSV file to database.
Supports the bangladesh_it_salary_dataset_1000_rows.csv format.
"""

import os
import sys
import csv
import django
from datetime import datetime
from decimal import Decimal

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
django.setup()

from django.utils.text import slugify
from apps.companies.models import Company
from apps.salaries.models import SalaryReport


# Experience level mapping from CSV format to model format
EXPERIENCE_MAP = {
    'Entry (0-1)': '0-1',
    'Mid (2-4)': '2-3',  # Closest match
    'Senior (5-8)': '5-7',  # Closest match
    'Lead (9+)': '10+',
}

# Location mapping from CSV format to model format
LOCATION_MAP = {
    'Dhaka': 'dhaka',
    'Chattogram': 'chittagong',
    'Sylhet': 'sylhet',
    'Khulna': 'khulna',
    'Rajshahi': 'rajshahi',
    'Barisal': 'barisal',
    'Rangpur': 'rangpur',
    'Mymensingh': 'mymensingh',
    'Remote': 'remote',
}


def get_or_create_company(name):
    """Get or create a company with proper defaults."""
    slug = slugify(name)
    company, created = Company.objects.get_or_create(
        slug=slug,
        defaults={
            'name': name,
            'industry': 'tech',  # Default for IT companies
            'verified': True,
            'report_count': 0,
        }
    )
    if created:
        print(f"  ✓ Created company: {name}")
    return company


def import_csv(filepath):
    """Import salary data from CSV file."""
    print(f"\n📊 Importing data from: {filepath}")
    print("=" * 60)
    
    if not os.path.exists(filepath):
        print(f"❌ File not found: {filepath}")
        return
    
    created_count = 0
    skipped_count = 0
    error_count = 0
    
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        
        for row in reader:
            try:
                # Get or create company
                company_name = row['company'].strip()
                company = get_or_create_company(company_name)
                
                # Map experience level
                exp_raw = row['experience_level'].strip()
                experience = EXPERIENCE_MAP.get(exp_raw, '2-3')  # Default to mid
                
                # Map location
                loc_raw = row['location'].strip()
                location = LOCATION_MAP.get(loc_raw, 'other')
                
                # Parse salary
                salary_monthly = Decimal(row['salary_monthly_bdt'].strip())
                
                # Parse submission date
                date_str = row['submission_date'].strip()
                submission_date = datetime.strptime(date_str, '%Y-%m-%d')
                
                # Job title
                job_title = row['job_title'].strip()
                
                # Create salary report
                salary_report = SalaryReport.objects.create(
                    company=company,
                    job_title=job_title,
                    job_title_slug=slugify(job_title),
                    salary_monthly=salary_monthly,
                    salary_annual=salary_monthly * 12,
                    experience_level=experience,
                    location=location,
                    verified=True,
                    is_anonymous=True,
                )
                
                # Update company report count
                company.report_count = company.salary_reports.count()
                company.save(update_fields=['report_count'])
                
                created_count += 1
                
                if created_count % 100 == 0:
                    print(f"  📝 Processed {created_count} records...")
                    
            except Exception as e:
                error_count += 1
                print(f"  ❌ Error processing row: {e}")
                continue
    
    print("\n" + "=" * 60)
    print(f"✅ Import complete!")
    print(f"   ✓ Created: {created_count} salary reports")
    print(f"   ⚠ Skipped: {skipped_count}")
    print(f"   ❌ Errors: {error_count}")
    print(f"   📊 Total companies: {Company.objects.count()}")
    print(f"   📊 Total salary reports: {SalaryReport.objects.count()}")


if __name__ == '__main__':
    if len(sys.argv) > 1:
        filepath = sys.argv[1]
    else:
        # Default path
        filepath = '/Users/night/Downloads/bangladesh_it_salary_dataset_1000_rows.csv'
    
    import_csv(filepath)
