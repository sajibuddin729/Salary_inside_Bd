"""
Custom Admin Dashboard Views
Beautiful admin panel for Salary Insight BD
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Avg, Sum, Min, Max
from django.db.models.functions import TruncMonth, TruncDate
from django.http import JsonResponse, HttpResponse
from django.core.paginator import Paginator
from django.utils import timezone
from django.contrib import messages
from datetime import timedelta
import json
import csv

from apps.salaries.models import SalaryReport
from apps.companies.models import Company, AdSlot
from apps.users.models import User


@staff_member_required
def dashboard_home(request):
    """Main dashboard with overview statistics."""
    
    # Time filters
    today = timezone.now().date()
    last_7_days = today - timedelta(days=7)
    last_30_days = today - timedelta(days=30)
    
    # Core stats
    total_reports = SalaryReport.objects.count()
    total_companies = Company.objects.count()
    total_users = User.objects.count()
    
    # Recent activity
    reports_today = SalaryReport.objects.filter(created_at__date=today).count()
    reports_7_days = SalaryReport.objects.filter(created_at__date__gte=last_7_days).count()
    reports_30_days = SalaryReport.objects.filter(created_at__date__gte=last_30_days).count()
    
    # Salary stats
    salary_stats = SalaryReport.objects.aggregate(
        avg_salary=Avg('salary_monthly'),
        min_salary=Min('salary_monthly'),
        max_salary=Max('salary_monthly'),
    )
    
    # Top companies by report count
    top_companies = Company.objects.annotate(
        reports=Count('salary_reports')
    ).order_by('-reports')[:10]
    
    # Reports by experience level
    experience_breakdown = SalaryReport.objects.values('experience_level').annotate(
        count=Count('id'),
        avg_salary=Avg('salary_monthly')
    ).order_by('-count')
    
    # Reports by location
    location_breakdown = SalaryReport.objects.values('location').annotate(
        count=Count('id'),
        avg_salary=Avg('salary_monthly')
    ).order_by('-count')
    
    # Top job titles
    top_job_titles = SalaryReport.objects.values('job_title').annotate(
        count=Count('id'),
        avg_salary=Avg('salary_monthly')
    ).order_by('-count')[:10]
    
    # Monthly trend (last 6 months)
    six_months_ago = today - timedelta(days=180)
    monthly_trend = SalaryReport.objects.filter(
        created_at__date__gte=six_months_ago
    ).annotate(
        month=TruncMonth('created_at')
    ).values('month').annotate(
        count=Count('id'),
        avg_salary=Avg('salary_monthly')
    ).order_by('month')
    
    # Recent reports
    recent_reports = SalaryReport.objects.select_related('company').order_by('-created_at')[:5]
    
    # Active ads count
    active_ads = AdSlot.objects.filter(is_active=True).count()
    
    context = {
        'total_reports': total_reports,
        'total_companies': total_companies,
        'total_users': total_users,
        'reports_today': reports_today,
        'reports_7_days': reports_7_days,
        'reports_30_days': reports_30_days,
        'salary_stats': salary_stats,
        'top_companies': top_companies,
        'experience_breakdown': experience_breakdown,
        'location_breakdown': location_breakdown,
        'top_job_titles': top_job_titles,
        'monthly_trend': list(monthly_trend),
        'recent_reports': recent_reports,
        'active_ads': active_ads,
    }
    
    return render(request, 'dashboard/home.html', context)


@staff_member_required
def salary_reports_list(request):
    """List all salary reports with filtering."""
    
    reports = SalaryReport.objects.select_related('company').order_by('-created_at')
    
    # Filters
    company_filter = request.GET.get('company')
    experience_filter = request.GET.get('experience')
    location_filter = request.GET.get('location')
    search = request.GET.get('search')
    flagged_only = request.GET.get('flagged')
    
    if company_filter:
        reports = reports.filter(company__slug=company_filter)
    if experience_filter:
        reports = reports.filter(experience_level=experience_filter)
    if location_filter:
        reports = reports.filter(location=location_filter)
    if search:
        reports = reports.filter(job_title__icontains=search)
    if flagged_only:
        reports = reports.filter(is_flagged=True)
    
    # Pagination
    paginator = Paginator(reports, 50)
    page = request.GET.get('page', 1)
    reports = paginator.get_page(page)
    
    # Filter options
    companies = Company.objects.all().order_by('name')
    experience_choices = SalaryReport.EXPERIENCE_CHOICES
    location_choices = SalaryReport.LOCATION_CHOICES
    
    context = {
        'reports': reports,
        'companies': companies,
        'experience_choices': experience_choices,
        'location_choices': location_choices,
        'current_filters': {
            'company': company_filter,
            'experience': experience_filter,
            'location': location_filter,
            'search': search,
            'flagged': flagged_only,
        }
    }
    
    return render(request, 'dashboard/salary_reports.html', context)


@staff_member_required
def salary_report_detail(request, report_id):
    """View/edit a single salary report."""
    report = get_object_or_404(SalaryReport, id=report_id)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'verify':
            report.verified = True
            report.save()
            messages.success(request, 'Report verified successfully.')
        elif action == 'flag':
            report.is_flagged = True
            report.save()
            messages.warning(request, 'Report flagged.')
        elif action == 'unflag':
            report.is_flagged = False
            report.save()
            messages.success(request, 'Report unflagged.')
        elif action == 'delete':
            report.delete()
            messages.success(request, 'Report deleted.')
            return redirect('dashboard:salary_reports')
        
        return redirect('dashboard:salary_report_detail', report_id=report_id)
    
    context = {
        'report': report,
    }
    
    return render(request, 'dashboard/salary_report_detail.html', context)


@staff_member_required
def companies_list(request):
    """List all companies."""
    
    companies = Company.objects.annotate(
        reports=Count('salary_reports'),
        avg_salary=Avg('salary_reports__salary_monthly')
    ).order_by('-reports')
    
    # Filters
    industry_filter = request.GET.get('industry')
    verified_filter = request.GET.get('verified')
    search = request.GET.get('search')
    
    if industry_filter:
        companies = companies.filter(industry=industry_filter)
    if verified_filter:
        companies = companies.filter(verified=(verified_filter == 'true'))
    if search:
        companies = companies.filter(name__icontains=search)
    
    # Pagination
    paginator = Paginator(companies, 50)
    page = request.GET.get('page', 1)
    companies = paginator.get_page(page)
    
    industry_choices = Company.INDUSTRY_CHOICES
    
    context = {
        'companies': companies,
        'industry_choices': industry_choices,
        'current_filters': {
            'industry': industry_filter,
            'verified': verified_filter,
            'search': search,
        }
    }
    
    return render(request, 'dashboard/companies.html', context)


@staff_member_required
def company_detail(request, company_slug):
    """View/edit a company."""
    company = get_object_or_404(Company, slug=company_slug)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'verify':
            company.verified = True
            company.save()
            messages.success(request, 'Company verified.')
        elif action == 'unverify':
            company.verified = False
            company.save()
            messages.warning(request, 'Company unverified.')
        elif action == 'update':
            company.industry = request.POST.get('industry', company.industry)
            company.description = request.POST.get('description', company.description)
            company.website = request.POST.get('website', company.website)
            company.save()
            messages.success(request, 'Company updated.')
        elif action == 'delete':
            company.delete()
            messages.success(request, 'Company deleted.')
            return redirect('dashboard:companies')
        
        return redirect('dashboard:company_detail', company_slug=company_slug)
    
    # Company salary reports
    reports = company.salary_reports.order_by('-created_at')[:20]
    
    # Stats
    stats = company.salary_reports.aggregate(
        avg_salary=Avg('salary_monthly'),
        min_salary=Min('salary_monthly'),
        max_salary=Max('salary_monthly'),
        total=Count('id')
    )
    
    context = {
        'company': company,
        'reports': reports,
        'stats': stats,
        'industry_choices': Company.INDUSTRY_CHOICES,
    }
    
    return render(request, 'dashboard/company_detail.html', context)


@staff_member_required
def ads_list(request):
    """Manage ad slots."""
    
    ads = AdSlot.objects.all().order_by('-created_at')
    
    context = {
        'ads': ads,
        'slot_choices': AdSlot.SLOT_CHOICES,
    }
    
    return render(request, 'dashboard/ads.html', context)


@staff_member_required
def ad_detail(request, ad_id):
    """View/edit an ad."""
    ad = get_object_or_404(AdSlot, id=ad_id)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'toggle':
            ad.is_active = not ad.is_active
            ad.save()
            status = 'activated' if ad.is_active else 'deactivated'
            messages.success(request, f'Ad {status}.')
        elif action == 'update':
            ad.brand_name = request.POST.get('brand_name', ad.brand_name)
            ad.link_url = request.POST.get('link_url', ad.link_url)
            ad.cta_text = request.POST.get('cta_text', ad.cta_text)
            ad.bg_color = request.POST.get('bg_color', ad.bg_color)
            ad.save()
            messages.success(request, 'Ad updated.')
        elif action == 'delete':
            ad.delete()
            messages.success(request, 'Ad deleted.')
            return redirect('dashboard:ads')
        
        return redirect('dashboard:ad_detail', ad_id=ad_id)
    
    context = {
        'ad': ad,
        'slot_choices': AdSlot.SLOT_CHOICES,
    }
    
    return render(request, 'dashboard/ad_detail.html', context)


@staff_member_required
def users_list(request):
    """List all users."""
    
    users = User.objects.annotate(
        reports=Count('salary_reports')
    ).order_by('-date_joined')
    
    # Filters
    staff_only = request.GET.get('staff')
    search = request.GET.get('search')
    
    if staff_only:
        users = users.filter(is_staff=True)
    if search:
        users = users.filter(email__icontains=search)
    
    # Pagination
    paginator = Paginator(users, 50)
    page = request.GET.get('page', 1)
    users = paginator.get_page(page)
    
    context = {
        'users': users,
    }
    
    return render(request, 'dashboard/users.html', context)


@staff_member_required
def export_data(request):
    """Export salary data to CSV."""
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="salary_data_export.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'Company', 'Job Title', 'Monthly Salary (BDT)', 'Annual Salary (BDT)',
        'Experience Level', 'Location', 'Verified', 'Created At'
    ])
    
    for report in SalaryReport.objects.select_related('company').iterator():
        writer.writerow([
            report.company.name,
            report.job_title,
            report.salary_monthly,
            report.salary_annual,
            report.experience_level,
            report.location,
            'Yes' if report.verified else 'No',
            report.created_at.strftime('%Y-%m-%d %H:%M'),
        ])
    
    return response


@staff_member_required
def analytics_api(request):
    """API endpoint for chart data."""
    
    chart_type = request.GET.get('chart', 'monthly_trend')
    
    if chart_type == 'monthly_trend':
        six_months_ago = timezone.now().date() - timedelta(days=180)
        data = list(SalaryReport.objects.filter(
            created_at__date__gte=six_months_ago
        ).annotate(
            month=TruncMonth('created_at')
        ).values('month').annotate(
            count=Count('id'),
        ).order_by('month'))
        
        for item in data:
            item['month'] = item['month'].strftime('%Y-%m') if item['month'] else ''
    
    elif chart_type == 'experience_breakdown':
        data = list(SalaryReport.objects.values('experience_level').annotate(
            count=Count('id'),
            avg_salary=Avg('salary_monthly')
        ))
        for item in data:
            item['avg_salary'] = float(item['avg_salary']) if item['avg_salary'] else 0
    
    elif chart_type == 'location_breakdown':
        data = list(SalaryReport.objects.values('location').annotate(
            count=Count('id'),
            avg_salary=Avg('salary_monthly')
        ))
        for item in data:
            item['avg_salary'] = float(item['avg_salary']) if item['avg_salary'] else 0
    
    elif chart_type == 'salary_ranges':
        ranges = {
            '0-30k': 0,
            '30-60k': 0,
            '60-90k': 0,
            '90-120k': 0,
            '120k+': 0,
        }
        for report in SalaryReport.objects.all():
            range_key = report.get_salary_range_display()
            ranges[range_key] = ranges.get(range_key, 0) + 1
        data = [{'range': k, 'count': v} for k, v in ranges.items()]
    
    else:
        data = []
    
    return JsonResponse({'data': data})
