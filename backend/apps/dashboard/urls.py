"""
Dashboard admin panel URLs.
Separate from the main frontend.
"""

from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    # Main dashboard
    path('', views.dashboard_home, name='home'),
    
    # Salary reports management
    path('salary-reports/', views.salary_reports_list, name='salary_reports'),
    path('salary-reports/<uuid:report_id>/', views.salary_report_detail, name='salary_report_detail'),
    
    # Companies management
    path('companies/', views.companies_list, name='companies'),
    path('companies/<slug:company_slug>/', views.company_detail, name='company_detail'),
    
    # Ads management
    path('ads/', views.ads_list, name='ads'),
    path('ads/<uuid:ad_id>/', views.ad_detail, name='ad_detail'),
    
    # Users management
    path('users/', views.users_list, name='users'),
    
    # Data export
    path('export/', views.export_data, name='export'),
    
    # API endpoints
    path('api/analytics/', views.analytics_api, name='analytics_api'),
]
