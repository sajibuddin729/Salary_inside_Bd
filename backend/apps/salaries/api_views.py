"""
JSON API views for frontend integrations + HTMX autocomplete.
"""

from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Q, Avg, Count, Min, Max
from .models import SalaryReport
from apps.companies.models import Company


@require_http_methods(["GET"])
def salary_search_api(request):
    """API endpoint for salary search (JSON)."""
    try:
        query = request.GET.get('q', '').strip()
        company = request.GET.get('company', '').strip()
        experience = request.GET.get('experience', '').strip()
        location = request.GET.get('location', '').strip()

        salaries = SalaryReport.objects.filter(verified=True, is_flagged=False).select_related('company')

        if query:
            salaries = salaries.filter(
                Q(job_title__icontains=query) |
                Q(company__name__icontains=query)
            )
        if company:
            salaries = salaries.filter(company__slug=company)
        if experience in dict(SalaryReport.EXPERIENCE_CHOICES):
            salaries = salaries.filter(experience_level=experience)
        if location in dict(SalaryReport.LOCATION_CHOICES):
            salaries = salaries.filter(location=location)

        stats = salaries.aggregate(
            avg_salary=Avg('salary_monthly'),
            min_salary=Min('salary_monthly'),
            max_salary=Max('salary_monthly'),
            count=Count('id')
        )

        data = {
            'success': True,
            'count': stats['count'],
            'stats': {
                'average': float(stats['avg_salary']) if stats['avg_salary'] else None,
                'minimum': float(stats['min_salary']) if stats['min_salary'] else None,
                'maximum': float(stats['max_salary']) if stats['max_salary'] else None,
            },
            'results': list(salaries.values(
                'id', 'job_title', 'salary_monthly', 'experience_level',
                'location', 'company__name', 'created_at'
            )[:50])
        }
        return JsonResponse(data)

    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@require_http_methods(["GET"])
def company_stats_api(request, slug):
    """API endpoint for company statistics (JSON)."""
    try:
        company = Company.objects.get(slug=slug, verified=True)
        salaries = SalaryReport.objects.filter(company=company, verified=True, is_flagged=False)

        stats = salaries.values('job_title').annotate(
            avg_salary=Avg('salary_monthly'),
            count=Count('id'),
            min_salary=Min('salary_monthly'),
            max_salary=Max('salary_monthly')
        ).order_by('-count')[:20]

        data = {
            'success': True,
            'company': {
                'name': company.name,
                'industry': company.industry,
                'total_reports': salaries.count(),
            },
            'job_statistics': list(stats)
        }
        return JsonResponse(data)

    except Company.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Company not found'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@require_http_methods(["GET"])
def job_titles_autocomplete_api(request):
    """Autocomplete for job title datalist (returns HTML <option> tags for HTMX)."""
    query = request.GET.get('q', '').strip()

    if len(query) < 2:
        return HttpResponse('')

    titles = list(
        SalaryReport.objects.filter(
            verified=True,
            job_title__icontains=query
        ).values_list('job_title', flat=True)
        .distinct()[:10]
    )

    # Return HTML datalist options for HTMX
    html = ''.join(f'<option value="{t}"></option>' for t in titles)
    return HttpResponse(html)


@csrf_exempt
@require_http_methods(["POST"])
def ai_chat_api(request):
    """AI Chatbot API for salary and job-related questions."""
    import json
    from django.conf import settings
    
    try:
        data = json.loads(request.body)
        user_message = data.get('message', '').strip()
        
        if not user_message:
            return JsonResponse({'success': False, 'error': 'Message is required'}, status=400)
        
        # Get some context from database for the AI
        top_companies = list(Company.objects.filter(verified=True).values_list('name', flat=True)[:20])
        
        # Get salary statistics
        salary_stats = SalaryReport.objects.filter(verified=True, is_flagged=False).aggregate(
            avg_salary=Avg('salary_monthly'),
            min_salary=Min('salary_monthly'),
            max_salary=Max('salary_monthly'),
            count=Count('id')
        )
        
        # Get popular job titles
        popular_jobs = list(
            SalaryReport.objects.filter(verified=True)
            .values('job_title')
            .annotate(count=Count('id'), avg=Avg('salary_monthly'))
            .order_by('-count')[:15]
        )
        
        # Experience-based salary data
        exp_data = list(
            SalaryReport.objects.filter(verified=True)
            .values('experience_level')
            .annotate(avg=Avg('salary_monthly'), count=Count('id'))
            .order_by('experience_level')
        )
        
        # Build context for AI
        context_info = f"""
You are a friendly AI assistant for Salary Insight BD, a platform providing transparent salary data for Bangladesh's job market.

Current database statistics:
- Total verified salary reports: {salary_stats['count']}
- Average salary: ৳{int(salary_stats['avg_salary'] or 0):,}/month
- Salary range: ৳{int(salary_stats['min_salary'] or 0):,} - ৳{int(salary_stats['max_salary'] or 0):,}/month

Top companies in database: {', '.join(top_companies[:10])}

Popular job titles with average salaries:
{chr(10).join([f"- {job['job_title']}: ৳{int(job['avg']):,}/month ({job['count']} reports)" for job in popular_jobs[:10]])}

Salary by experience level:
{chr(10).join([f"- {exp['experience_level']} years: ৳{int(exp['avg']):,}/month ({exp['count']} reports)" for exp in exp_data])}

Guidelines:
1. Answer questions about salaries, jobs, and career in Bangladesh
2. Use Bangladeshi Taka (৳) for all salary amounts
3. Be helpful about salary negotiation, career advice, and job market trends
4. If user asks about their potential salary, use the database statistics to give estimates
5. Keep responses conversational and helpful
6. Always speak Bangla if user writes in Bangla, otherwise respond in English
7. Be concise but informative
"""

        try:
            from openai import OpenAI
            client = OpenAI(api_key=settings.OPENAI_API_KEY)
            
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": context_info},
                    {"role": "user", "content": user_message}
                ],
                max_tokens=500,
                temperature=0.7
            )
            
            ai_response = response.choices[0].message.content
            return JsonResponse({'success': True, 'response': ai_response})
            
        except ImportError:
            return JsonResponse({
                'success': False, 
                'error': 'OpenAI library not installed. Run: pip install openai'
            }, status=500)
        except Exception as e:
            return JsonResponse({'success': False, 'error': f'AI Error: {str(e)}'}, status=500)
    
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)
