"""
Salary views — HTMX-compatible with full business logic.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_protect
from django.db.models import Q, Avg, Count, Min, Max
from django.core.paginator import Paginator
from django.http import JsonResponse, HttpResponse
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta
from bleach import clean
import logging
import difflib

from .models import SalaryReport, SalaryStatistic
from apps.companies.models import Company, AdSlot
from .forms import SalaryReportForm, AdvertiseForm

logger = logging.getLogger(__name__)


def _get_client_ip(request):
    """Extract real client IP, handles proxies."""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def _sanitize(value):
    """Sanitize user input to prevent XSS."""
    return clean(str(value), tags=[], strip=True)


def _get_sidebar_ads(slot):
    """Return active ads for a given slot."""
    now = timezone.now()
    return AdSlot.objects.filter(
        slot=slot,
        is_active=True,
        active_from__lte=now
    ).filter(
        Q(active_until__isnull=True) | Q(active_until__gte=now)
    ).order_by('?')

def _get_page_ads():
    """Returns a dictionary of ads for various global positions."""
    return {
        'homepage_ads': _get_sidebar_ads('homepage_top'),
        'sidebar_ads': _get_sidebar_ads('homepage_sidebar') or _get_sidebar_ads('results_sidebar'),
        'global_banner': _get_sidebar_ads('homepage_top').first(),
    }


def home(request):
    """Home page — search form, stats, trending companies, recent reports."""
    # Global stats
    total_entries = SalaryReport.objects.filter(verified=True, is_flagged=False).count()
    total_companies = Company.objects.filter(verified=True).count()
    avg_salary = SalaryReport.objects.filter(verified=True, is_flagged=False).aggregate(
        avg=Avg('salary_monthly')
    )['avg'] or 0
    top_salary = SalaryReport.objects.filter(verified=True, is_flagged=False).aggregate(
        top=Max('salary_monthly')
    )['top'] or 0

    # Trending companies (most reports in last 30 days)
    thirty_days_ago = timezone.now() - timedelta(days=30)
    trending_companies = Company.objects.filter(
        verified=True,
        salary_reports__verified=True,
        salary_reports__created_at__gte=thirty_days_ago
    ).annotate(
        recent_count=Count('salary_reports')
    ).order_by('-recent_count')[:8]

    # Recent salary reports (top list with numbered badge)
    recent_reports = SalaryReport.objects.filter(
        verified=True, is_flagged=False
    ).select_related('company').order_by('-created_at')[:6]

    # Anonymous reports list (second box on homepage)
    recent_anonymous = SalaryReport.objects.filter(
        verified=True, is_flagged=False
    ).select_related('company').order_by('-created_at')[:8]

    # All companies for dropdown
    companies = Company.objects.filter(verified=True).order_by('name')
    experience_choices = SalaryReport.EXPERIENCE_CHOICES
    location_choices = SalaryReport.LOCATION_CHOICES

    # Ads for homepage
    homepage_ads = _get_sidebar_ads('homepage_top')

    context = {
        'total_entries': total_entries,
        'total_companies': total_companies,
        'avg_salary': round(avg_salary),
        'top_salary': round(top_salary),
        'trending_companies': trending_companies,
        'recent_reports': recent_reports,
        'recent_anonymous': recent_anonymous,
        'companies': companies,
        'experience_choices': experience_choices,
        'location_choices': location_choices,
    }
    context.update(_get_page_ads())
    return render(request, 'salary/home_premium.html', context)


@require_http_methods(["GET", "POST"])
def search_salary(request):
    """Salary search — returns full page or HTMX partial with smart matching."""
    company_slug = request.GET.get('company', '').strip()
    job_title_q = _sanitize(request.GET.get('job_title', '').strip())
    experience = request.GET.get('experience', '').strip()
    location = request.GET.get('location', '').strip()

    base_salaries = SalaryReport.objects.filter(verified=True, is_flagged=False).select_related('company')
    salaries = base_salaries

    # Apply filters
    if company_slug:
        # Check if it's a slug or a name
        salaries = salaries.filter(Q(company__slug=company_slug) | Q(company__name__icontains=company_slug))
    
    # Smart job title matching
    related_job_titles = []
    search_mode = 'exact'  # 'exact', 'partial', 'not_found'
    
    if job_title_q:
        query_lower = job_title_q.lower()
        words = [w for w in job_title_q.split() if len(w) > 2]  # Filter short words
        
        # First try exact/contains match
        exact_match = salaries.filter(job_title__icontains=job_title_q)
        
        if exact_match.exists():
            salaries = exact_match
            search_mode = 'exact'
        else:
            # No exact match found - look for related job titles with fuzzy/typo matching
            # Get all unique job titles with their counts for popularity sorting
            job_title_counts = list(
                base_salaries.values('job_title')
                .annotate(count=Count('id'))
                .order_by('-count')
            )
            
            # Get unique titles for fuzzy matching
            unique_titles = list(set(item['job_title'] for item in job_title_counts))
            unique_titles_lower = [t.lower() for t in unique_titles]
            
            # Use difflib for fuzzy/typo-tolerant matching
            # Find close matches for the query (handles spelling mistakes)
            fuzzy_matches = difflib.get_close_matches(
                query_lower, 
                unique_titles_lower, 
                n=10,  # Get top 10 fuzzy matches
                cutoff=0.5  # 50% similarity threshold
            )
            
            # Also check fuzzy matching for each word in the query
            for word in words if words else [query_lower]:
                if len(word) > 3:  # Only for longer words
                    word_matches = difflib.get_close_matches(
                        word.lower(),
                        unique_titles_lower,
                        n=5,
                        cutoff=0.4  # Lower threshold for word matching
                    )
                    fuzzy_matches.extend(word_matches)
            
            # Map lowercase matches back to original titles
            fuzzy_match_titles = []
            for fm in fuzzy_matches:
                for title in unique_titles:
                    if title.lower() == fm and title not in fuzzy_match_titles:
                        fuzzy_match_titles.append(title)
                        break
            
            # Score each title by relevance
            scored_titles = []
            for item in job_title_counts:
                title = item['job_title']
                title_lower = title.lower()
                title_words = [w.lower() for w in title.split()]
                score = 0
                
                # Check if query appears in title
                if query_lower in title_lower:
                    score += 10
                
                # Check if title appears in query
                if title_lower in query_lower:
                    score += 5
                
                # Check each word from query against title
                for word in words if words else [query_lower]:
                    word_lower = word.lower()
                    if len(word_lower) > 2:
                        # Full word match
                        if word_lower in title_lower:
                            score += 5
                        # Partial word match (word appears in any title word)
                        for tw in title_words:
                            if word_lower in tw or tw in word_lower:
                                score += 2
                                break
                
                # Check each word from title against query
                for tw in title_words:
                    if len(tw) > 3 and tw in query_lower:
                        score += 3
                
                # Fuzzy/typo match bonus - high score for close matches
                if title in fuzzy_match_titles:
                    # Calculate similarity ratio for ranking
                    ratio = difflib.SequenceMatcher(None, query_lower, title_lower).ratio()
                    score += int(ratio * 15)  # Up to 15 points for perfect fuzzy match
                
                if score > 0:
                    scored_titles.append((title, score, item['count']))
            
            # Sort by score descending, then by popularity
            scored_titles.sort(key=lambda x: (-x[1], -x[2], x[0]))
            
            # If we found related titles, use them
            if scored_titles:
                related_job_titles = list(dict.fromkeys([t[0] for t in scored_titles[:5]]))  # Unique, keep order
                
                # Build query for related titles
                related_q = Q()
                for title, score, _ in scored_titles[:5]:
                    related_q |= Q(job_title__iexact=title)
                
                partial_match = salaries.filter(related_q)
                if partial_match.exists():
                    salaries = partial_match
                    search_mode = 'partial'
                else:
                    search_mode = 'not_found'
                    salaries = base_salaries.none()
            else:
                # No related titles found - suggest popular job titles instead
                search_mode = 'not_found'
                salaries = base_salaries.none()
                
                # Get top 5 most popular job titles as suggestions
                popular_titles = [item['job_title'] for item in job_title_counts[:5]]
                related_job_titles = popular_titles
    
    if experience and experience in dict(SalaryReport.EXPERIENCE_CHOICES):
        salaries = salaries.filter(experience_level=experience)
    if location and location in dict(SalaryReport.LOCATION_CHOICES):
        salaries = salaries.filter(location=location)

    # Statistics
    stats = salaries.aggregate(
        avg_salary=Avg('salary_monthly'),
        min_salary=Min('salary_monthly'),
        max_salary=Max('salary_monthly'),
        total=Count('id')
    )
    
    # Track if suggestions are from other companies
    other_company_suggestions = []
    
    # If we have a company filter but no results, get suggestions from other companies
    if company_slug and stats['total'] == 0 and job_title_q:
        # Get 5 salary entries with similar job titles from OTHER companies
        other_salaries = base_salaries.filter(job_title__icontains=job_title_q)
        if not other_salaries.exists():
            # Try fuzzy match - get popular titles with the query word
            query_lower = job_title_q.lower()
            all_titles = list(base_salaries.values('job_title').annotate(count=Count('id')).order_by('-count'))
            matching_titles = []
            for item in all_titles:
                if query_lower in item['job_title'].lower():
                    matching_titles.append(item['job_title'])
            if matching_titles:
                other_salaries = base_salaries.filter(job_title__in=matching_titles[:3])
            else:
                # Fall back to popular entries
                other_salaries = base_salaries.all()
        
        other_company_data = list(
            other_salaries.values('job_title', 'company__name', 'salary_monthly', 'experience_level')
            .order_by('-salary_monthly')[:5]
        )
        other_company_suggestions = other_company_data

    # Experience-level breakdown
    experience_breakdown = list(
        salaries.values('experience_level').annotate(
            avg=Avg('salary_monthly'),
            count=Count('id')
        ).order_by('experience_level')
    )

    # Salary distribution buckets for chart
    salary_dist = []
    buckets = [
        (0, 30000, '0-30k'),
        (30000, 60000, '30-60k'),
        (60000, 90000, '60-90k'),
        (90000, 120000, '90-120k'),
        (120000, 10000000, '120k+'),
    ]
    for low, high, label in buckets:
        cnt = salaries.filter(salary_monthly__gte=low, salary_monthly__lt=high).count()
        salary_dist.append({'label': label, 'count': cnt})

    # Recent entries
    recent = salaries.order_by('-created_at')[:10]

    # Sidebar ads
    sidebar_ads = _get_sidebar_ads('results_sidebar')

    # Search description
    company_obj = None
    if company_slug:
        company_obj = Company.objects.filter(slug=company_slug).first()

    context = {
        'stats': stats,
        'experience_breakdown': experience_breakdown,
        'salary_dist': salary_dist,
        'recent': recent,
        'company_obj': company_obj,
        'company_slug': company_slug,
        'job_title_q': job_title_q,
        'experience': experience,
        'location': location,
        'experience_choices': SalaryReport.EXPERIENCE_CHOICES,
        'location_choices': SalaryReport.LOCATION_CHOICES,
        'companies': Company.objects.filter(verified=True).order_by('name'),
        'search_mode': search_mode if job_title_q else 'none',
        'related_job_titles': related_job_titles,
        'other_company_suggestions': other_company_suggestions,
    }
    context.update(_get_page_ads())
    context['sidebar_ads'] = _get_sidebar_ads('results_sidebar')

    # HTMX request → return only the results partial
    if request.headers.get('HX-Request'):
        return render(request, 'salary/partials/search_results.html', context)

    return render(request, 'salary/search.html', context)


@csrf_protect
@require_http_methods(["GET", "POST"])
def submit_salary(request):
    """Submit salary anonymously with duplicate/spam detection."""
    if request.method == 'POST':
        form = SalaryReportForm(request.POST)
        client_ip = _get_client_ip(request)

        if form.is_valid():
            salary = form.save(commit=False)
            
            # Handle string-based company input
            company_name_str = form.cleaned_data.get('company_name').strip()
            # Try to find existing company (case-insensitive)
            existing_company = Company.objects.filter(name__iexact=company_name_str).first()
            if existing_company:
                company = existing_company
            else:
                # Create new company - auto-verify so it shows in search
                from django.utils.text import slugify
                company = Company.objects.create(
                    name=company_name_str,
                    slug=slugify(company_name_str),
                    verified=True,  # Auto-verify so submissions are immediately visible
                    industry='other'
                )
            salary.company = company
            
            salary.is_anonymous = True
            salary.submission_ip = client_ip
            salary.verified = True  # auto-verified after passing form validation

            # Spam check: same IP, same company, same job title within 24 hours
            recent_cutoff = timezone.now() - timedelta(hours=24)
            duplicate = SalaryReport.objects.filter(
                submission_ip=client_ip,
                company=salary.company,
                job_title__iexact=salary.job_title,
                created_at__gte=recent_cutoff
            ).exists()

            if duplicate:
                salary.is_flagged = True  # Flag but still save

            # Abnormal salary check: > 3x median for same role
            existing = SalaryReport.objects.filter(
                job_title__icontains=salary.job_title,
                verified=True
            ).aggregate(avg=Avg('salary_monthly'))['avg']
            if existing and float(salary.salary_monthly) > (existing * 5):
                salary.is_flagged = True

            salary.save()

            # Update company report count
            salary.company.report_count = SalaryReport.objects.filter(
                company=salary.company, verified=True
            ).count()
            salary.company.save(update_fields=['report_count'])

            logger.info(f'Salary submitted: {salary.job_title} @ {salary.company} from {client_ip}')

            if request.headers.get('HX-Request'):
                return render(request, 'salary/partials/submit_success.html', {'salary': salary})

            messages.success(request, 'Thank you! Your salary data has been submitted anonymously.')
            return redirect('salary:home')
        else:
            if request.headers.get('HX-Request'):
                return render(request, 'salary/partials/submit_form.html', {
                    'form': form,
                    'companies': Company.objects.filter(verified=True).order_by('name'),
                })
    else:
        form = SalaryReportForm()

    # Common job title suggestions for datalist
    job_title_suggestions = list(
        SalaryReport.objects.filter(verified=True)
        .values_list('job_title', flat=True)
        .distinct()[:30]
    )

    return render(request, 'salary/submit.html', {
        'form': form,
        'companies': Company.objects.filter(verified=True).order_by('name'),
        'job_title_suggestions': job_title_suggestions,
    })


def company_detail(request, slug):
    """Company page with per-role salary breakdown."""
    company = get_object_or_404(Company, slug=slug)

    salaries = SalaryReport.objects.filter(
        company=company, verified=True, is_flagged=False
    )

    # Per-role breakdown
    role_stats = list(
        salaries.values('job_title').annotate(
            avg_salary=Avg('salary_monthly'),
            min_salary=Min('salary_monthly'),
            max_salary=Max('salary_monthly'),
            count=Count('id')
        ).order_by('-count')[:15]
    )

    # Overall stats
    overall = salaries.aggregate(
        avg=Avg('salary_monthly'),
        max=Max('salary_monthly'),
        min=Min('salary_monthly'),
        total=Count('id')
    )

    # Recent salaries
    recent = salaries.order_by('-created_at')[:8]

    # Sidebar ads for company page
    sidebar_ads = _get_sidebar_ads('company_sidebar')
    promo_ad = _get_sidebar_ads('company_promo')
    promo_ad = promo_ad[0] if promo_ad else None

    # Other companies in same industry
    related_companies = Company.objects.filter(
        industry=company.industry, verified=True
    ).exclude(pk=company.pk)[:4]

    context = {
        'company': company,
        'role_stats': role_stats,
        'overall': overall,
        'recent': recent,
        'promo_ad': promo_ad,
        'related_companies': related_companies,
    }
    context.update(_get_page_ads())
    context['sidebar_ads'] = _get_sidebar_ads('company_sidebar')

    if request.headers.get('HX-Request'):
        return render(request, 'salary/partials/company_salaries.html', context)

    return render(request, 'salary/company_detail.html', context)


def job_title_page(request, slug):
    """SEO page for a specific job title — browse by role."""
    # Convert slug back to readable title
    job_title = slug.replace('-', ' ').title()

    salaries = SalaryReport.objects.filter(
        job_title__icontains=job_title.split()[0],
        verified=True,
        is_flagged=False
    ).select_related('company')

    # Stats
    stats = salaries.aggregate(
        avg=Avg('salary_monthly'),
        min=Min('salary_monthly'),
        max=Max('salary_monthly'),
        total=Count('id')
    )

    # Per-company breakdown
    company_breakdown = list(
        salaries.values('company__name', 'company__slug').annotate(
            avg_salary=Avg('salary_monthly'),
            count=Count('id')
        ).order_by('-avg_salary')[:20]
    )

    # Experience breakdown
    exp_breakdown = list(
        salaries.values('experience_level').annotate(
            avg=Avg('salary_monthly'),
            count=Count('id')
        ).order_by('experience_level')
    )

    context = {
        'job_title': job_title,
        'slug': slug,
        'stats': stats,
        'company_breakdown': company_breakdown,
        'exp_breakdown': exp_breakdown,
        'companies': Company.objects.filter(verified=True).order_by('name'),
        'experience_choices': SalaryReport.EXPERIENCE_CHOICES,
    }
    context.update(_get_page_ads())
    context['sidebar_ads'] = _get_sidebar_ads('results_sidebar')
    return render(request, 'salary/job_title.html', context)


def trending(request):
    """Trending / insights page — top companies, roles, weekly stats."""
    thirty_days = timezone.now() - timedelta(days=30)
    seven_days = timezone.now() - timedelta(days=7)

    # Top paying companies - filter flagged reports
    top_paying = Company.objects.filter(
        verified=True,
        salary_reports__verified=True,
        salary_reports__is_flagged=False
    ).annotate(
        avg_salary=Avg('salary_reports__salary_monthly'),
        total_reports=Count('salary_reports')
    ).filter(total_reports__gte=1).order_by('-avg_salary').distinct()[:6]

    # Most submitted roles - exclude flagged
    top_roles = list(
        SalaryReport.objects.filter(verified=True, is_flagged=False)
        .values('job_title', 'job_title_slug')
        .annotate(count=Count('id'), avg=Avg('salary_monthly'))
        .order_by('-count')[:10]
    )

    # Recent weekly activity - exclude flagged
    weekly_submissions = SalaryReport.objects.filter(
        created_at__gte=seven_days, verified=True, is_flagged=False
    ).count()

    # Most active companies - exclude flagged
    most_active = Company.objects.filter(
        salary_reports__created_at__gte=thirty_days,
        salary_reports__verified=True,
        salary_reports__is_flagged=False
    ).annotate(
        recent_count=Count('salary_reports')
    ).order_by('-recent_count')[:6]

    context = {
        'top_paying': top_paying,
        'top_roles': top_roles,
        'weekly_submissions': weekly_submissions,
        'most_active': most_active,
        'companies': Company.objects.filter(verified=True).order_by('name'),
    }
    context.update(_get_page_ads())
    context['sidebar_ads'] = _get_sidebar_ads('results_sidebar')
    return render(request, 'salary/trending.html', context)


def advertise(request):
    """Advertise / contact page for brands wanting ad slots."""
    if request.method == 'POST':
        form = AdvertiseForm(request.POST)
        if form.is_valid():
            form.save()
            if request.headers.get('HX-Request'):
                return HttpResponse(
                    '<div class="p-4 bg-green-100 text-green-800 rounded-lg text-center">'
                    '<p class="font-bold">Thank you!</p>'
                    '<p>We will contact you within 24 hours.</p></div>'
                )
            messages.success(request, 'Thank you! We will contact you within 24 hours.')
            return redirect('salary:advertise')
    else:
        form = AdvertiseForm()

    return render(request, 'salary/advertise.html', {'form': form})


def ad_click(request, ad_id):
    """Track ad click and redirect."""
    try:
        ad = AdSlot.objects.get(pk=ad_id)
        ad.click_count += 1
        ad.save(update_fields=['click_count'])
        return redirect(ad.link_url)
    except AdSlot.DoesNotExist:
        return redirect('/')


def quiz(request):
    """Is Your Salary Fair? quiz page."""
    experience_choices = SalaryReport.EXPERIENCE_CHOICES
    location_choices = SalaryReport.LOCATION_CHOICES
    
    context = {
        'experience_choices': experience_choices,
        'location_choices': location_choices,
    }
    context.update(_get_page_ads())
    return render(request, 'salary/quiz.html', context)


def terms(request):
    """Terms and Conditions page."""
    return render(request, 'salary/terms.html')


def privacy(request):
    """Privacy Policy page."""
    return render(request, 'salary/privacy.html')


def compare(request):
    """Salary Compare Tool page - redirects to home with compare section."""
    from django.shortcuts import redirect
    return redirect('/#compare-tool')


def manifest(request):
    """PWA manifest.json for SEO and installability."""
    manifest_data = {
        "name": "Salary Insight BD",
        "short_name": "SalaryBD",
        "description": "Bangladesh's #1 salary transparency platform. Compare salaries, submit anonymously, know your worth.",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#ffffff",
        "theme_color": "#e63946",
        "orientation": "portrait-primary",
        "scope": "/",
        "lang": "en",
        "categories": ["business", "finance", "productivity"],
        "icons": [
            {
                "src": "/static/images/icon.png",
                "sizes": "192x192",
                "type": "image/png",
                "purpose": "any maskable"
            },
            {
                "src": "/static/images/icon.png",
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "any maskable"
            }
        ],
        "screenshots": [
            {
                "src": "/static/images/og-image.png",
                "sizes": "1200x630",
                "type": "image/png",
                "form_factor": "wide"
            }
        ],
        "related_applications": [],
        "prefer_related_applications": False
    }
    return JsonResponse(manifest_data, content_type='application/manifest+json')
