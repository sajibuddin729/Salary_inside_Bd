"""
API URLs for salary data.
"""

from django.urls import path
from . import api_views

app_name = 'salary_api'

urlpatterns = [
    path('search/', api_views.salary_search_api, name='search'),
    path('companies/<slug:slug>/stats/', api_views.company_stats_api, name='company_stats'),
    path('job-titles/autocomplete/', api_views.job_titles_autocomplete_api, name='job_titles'),
    path('chat/', api_views.ai_chat_api, name='ai_chat'),
]
