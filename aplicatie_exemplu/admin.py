from django.contrib import admin
from .models import ProfilUtilizator
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User

# Register your models here.
from .models import Categorie, Brand, Animal, Produs, VariantaProdus, ImagineProdus, Promotii

# Schimbare mod afisare

class ImagineProdusAdmin(admin.ModelAdmin):
    # Cerinta 
    fieldsets = [(
        'Principal',
        {
            "fields": ['produs', 'imagine', 'este_principala']
        }
    ),
    (
        'Asociere Poza - Varianta (Optional)', 
        {
            'classes' : ['collapse'],
            'fields' : ['varianta'],
        },
    ),
    ]
    search_fields = ['produs__nume_produs', 'varianta__valoare_variatie']
    list_filter = ['este_principala']
    
class CategorieAdmin(admin.ModelAdmin):
    search_fields = ['nume_categorie', 'descriere']
    ordering = []

class BrandAdmin(admin.ModelAdmin):
    search_fields = ['nume_brand', 'descriere']
    ordering = ['nume_brand']

class AnimalAdmin(admin.ModelAdmin):
    search_fields = ['specie', 'descriere']

class ProdusAdmin(admin.ModelAdmin):
    search_fields = ['nume_produs', 'categorie__nume_categorie']
    ordering = ['nume_produs']
    list_filter = ['categorie', 'brand', 'pentru_animale']
    list_per_page = 5

class VariantaProdusAdmin(admin.ModelAdmin):
    search_fields = ['produs__nume_produs', 'valoare_variatie']
    ordering = ['produs__nume_produs', 'pret']
    list_filter = ['produs__categorie__nume_categorie']
    list_per_page = 5

class PromotiiAdmin(admin.ModelAdmin):
    list_display = ['nume', 'data_creare', 'data_expirare', 'discount']
    list_filter = ['data_expirare']
    search_fields = ['nume']
    filter_horizontal = ['categorii'] # folosit pentru adaugarea/stergerea mai usoara a categoriilor
    # glisand in dreapta le adaugi, glisand in stanga le stergi
    
    




# Inregistrare normala a restului de modele
admin.site.register(Categorie, CategorieAdmin)
admin.site.register(Brand, BrandAdmin)
admin.site.register(Animal, AnimalAdmin)
admin.site.register(Produs, ProdusAdmin)
admin.site.register(VariantaProdus, VariantaProdusAdmin)
admin.site.register(ImagineProdus, ImagineProdusAdmin)
admin.site.register(Promotii, PromotiiAdmin)

# Administrare site
admin.site.site_header = "Panou de Administrare PetShop"
admin.site.site_title = "Administrare Petshop"
admin.site.index_title = "Bine ai venit in Panoul de Administrare"


# TASK 6 - AFISARE IN ADMIN.PY A DATELOR DIN PROFILUTILIZATOR
# 1. Definim un "Inline" (o secțiune atașată)
class ProfilInline(admin.StackedInline):
    model = ProfilUtilizator
    can_delete = False
    verbose_name_plural = 'Profil Utilizator'

# 2. Creăm un nou Admin pentru User care include Inline-ul
class CustomUserAdmin(UserAdmin):
    inlines = (ProfilInline, )

# 3. "Dezregistrăm" adminul vechi si il punem pe cel nou
admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)