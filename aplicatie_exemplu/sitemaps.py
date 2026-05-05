from django.contrib.sitemaps import Sitemap 
from django.urls import reverse 
from .models import Produs 

class StaticViewSitemap(Sitemap):
    changefreq = "daily"
    priority = 0.5 
    def items(self):
        # Numele view-urilor statice 
        return [
            'index', 'despre', 'contact', 'info', 'lista_produse', 'login', 'register'
        ]
    def location(self, item):
        # returneaza url-ul pentru fiecare item 
        return reverse(item)