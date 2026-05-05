from django.urls import path
from django.contrib.sitemaps.views import sitemap
from .sitemaps import StaticViewSitemap
from django.contrib.sitemaps import GenericSitemap
from .models import Produs

from . import views


# Sitemap Generic
info_produse = {
    'queryset': Produs.objects.all()
}
sitemap_custom = {
    'statice' : StaticViewSitemap, 
    'produse': GenericSitemap(info_produse, priority= 0.6)
}


urlpatterns = [
    path("", views.index, name="index"),
    path("pag1", views.pag1, name="f"),
    path("pag2", views.pag2, name="g"),
    path("despre/", views.despre, name="despre"),
    path("contact/", views.contact, name="contact"),
    path ("info/", views.info, name="info"),
    path("exemplu_simplu", views.afis_template2, name="exemplu2"),
    path('log/', views.log, name='log'),
    path('produse/', views.lista_produse, name = 'lista_produse'),
    path('produs/<int:produs_id>/', views.detalii_produs, name = "detalii_produs"),
    path('categorii/<str:nume_categorie>', views.afisare_categorie, name = "afisare_categorie"),
    path('adaugare_produs/', views.adaugare_produs, name='adaugare_produs'),
    path('login/', views.custom_login_view, name='login'),
    path('logout/',views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),
    path('profil/', views.profil, name='profil'),
    path('schimbare-parola/', views.change_password_view, name='schimbare_parola'),
    path('confirma_mail/<str:cod>/', views.confirma_mail, name='confirma_mail'),
    path('promotii/', views.creare_promotie, name='creare_promotie'),
    path('sitemap.xml', 
        sitemap,
        {'sitemaps': sitemap_custom},
        name='django.contrib.sitemaps.views.sitemap' 
    )
]
