"""
SEO views for sitemaps and robots.txt
"""

from django.http import HttpResponse
from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from apps.salaries.models import SalaryReport
from apps.companies.models import Company
from datetime import datetime


class SalarySitemap(Sitemap):
    """Sitemap for salary reports."""
    changefreq = 'weekly'
    priority = 0.8
    protocol = 'https'
    
    def items(self):
        return SalaryReport.objects.filter(verified=True).order_by('-created_at')[:500]
    
    def location(self, item):
        return reverse('salary:company_detail', kwargs={'slug': item.company.slug})
    
    def lastmod(self, item):
        return item.updated_at


class CompanySitemap(Sitemap):
    """Sitemap for companies."""
    changefreq = 'weekly'
    priority = 0.9
    protocol = 'https'
    
    def items(self):
        return Company.objects.filter(verified=True).order_by('-created_at')
    
    def location(self, item):
        return reverse('salary:company_detail', kwargs={'slug': item.slug})
    
    def lastmod(self, item):
        return item.updated_at


class StaticSitemap(Sitemap):
    """Sitemap for static pages."""
    changefreq = 'weekly'
    priority = 0.7
    protocol = 'https'
    
    def items(self):
        return [
            {'url': '/', 'priority': 1.0, 'changefreq': 'daily'},
            {'url': '/search/', 'priority': 0.9, 'changefreq': 'daily'},
            {'url': '/submit/', 'priority': 0.8, 'changefreq': 'monthly'},
            {'url': '/trending/', 'priority': 0.8, 'changefreq': 'daily'},
            {'url': '/advertise/', 'priority': 0.5, 'changefreq': 'monthly'},
            {'url': '/quiz/', 'priority': 0.6, 'changefreq': 'monthly'},
            {'url': '/terms/', 'priority': 0.3, 'changefreq': 'yearly'},
            {'url': '/privacy/', 'priority': 0.3, 'changefreq': 'yearly'},
        ]
    
    def location(self, item):
        return item['url']
    
    def priority(self, item):
        return item.get('priority', 0.5)
    
    def changefreq(self, item):
        return item.get('changefreq', 'weekly')


def robots_txt(request):
    """Generate robots.txt dynamically with best SEO practices."""
    
    host = request.get_host()
    if ':' in host:
        host = host.split(':')[0]
    
    content = f"""# Robots.txt for Salary Insight BD
# https://salaryinsightbd.com

User-agent: *
Allow: /
Allow: /search/
Allow: /companies/
Allow: /jobs/
Allow: /trending/
Allow: /advertise/

# Disallow admin and private areas
Disallow: /admin/
Disallow: /panel/
Disallow: /accounts/login/
Disallow: /accounts/logout/
Disallow: /accounts/register/
Disallow: /api/
Disallow: /*?*
Disallow: /static/admin/

# Google specific
User-agent: Googlebot
Allow: /
Crawl-delay: 0

# Bing specific
User-agent: Bingbot
Allow: /
Crawl-delay: 1

# Yandex specific
User-agent: Yandex
Allow: /
Crawl-delay: 2

# Baidu specific
User-agent: Baiduspider
Allow: /
Crawl-delay: 2

# Block AI crawlers that don't respect content
User-agent: GPTBot
Disallow: /

User-agent: ChatGPT-User
Disallow: /

User-agent: CCBot
Disallow: /

User-agent: anthropic-ai
Disallow: /

User-agent: Google-Extended
Disallow: /

# Sitemaps
Sitemap: https://{host}/sitemap.xml

# Host
Host: https://{host}
"""
    
    return HttpResponse(content, content_type='text/plain; charset=utf-8')
