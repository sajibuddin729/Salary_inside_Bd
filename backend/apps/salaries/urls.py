"""
Salary URLs — all pages including HTMX partials.
"""

from django.urls import path
from . import views

app_name = 'salary'

urlpatterns = [
    path('', views.home, name='home'),
    path('search/', views.search_salary, name='search'),
    path('submit/', views.submit_salary, name='submit'),
    path('companies/<slug:slug>/', views.company_detail, name='company_detail'),
    path('jobs/<slug:slug>/', views.job_title_page, name='job_title'),
    path('trending/', views.trending, name='trending'),
    path('advertise/', views.advertise, name='advertise'),
    path('ads/click/<uuid:ad_id>/', views.ad_click, name='ad_click'),
    path('quiz/', views.quiz, name='quiz'),
    path('terms/', views.terms, name='terms'),
    path('privacy/', views.privacy, name='privacy'),
    path('compare/', views.compare, name='compare'),
    path('manifest.json', views.manifest, name='manifest'),
]
