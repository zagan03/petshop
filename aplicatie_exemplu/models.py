from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.conf import settings
from django.urls import reverse 
# Create your models here.

class Categorie(models.Model):
    # id_categorie este creat implicit de django ca PK
    nume_categorie = models.CharField(max_length=100, unique=True)
    descriere = models.TextField(blank=True, null=True)
    iconita = models.CharField(max_length=100, null = True, blank = True)
    def __str__(self):
        return self.nume_categorie
    class Meta:
        verbose_name = "Categorie"
        verbose_name_plural = "Categorii"
class Brand(models.Model):
    nume_brand = models.CharField(max_length = 100, unique = True )
    descriere = models.TextField(blank = True, null = True)
    def __str__(self):
        return self.nume_brand
    class Meta:
        verbose_name = "Brand"
        verbose_name_plural = "Branduri"
class Animal(models.Model):
    specie = models.CharField(max_length = 50, unique = True)
    descriere = models.TextField(blank = True, null = True)
    ordin_sortare = models.IntegerField(default = 0)
    imagine_specie = models.ImageField(
        upload_to='animale_imagini/', 
        null=True,  
        blank=True
    )
    def __str__(self):
        return self.specie
    class Meta:
        verbose_name = "Animal"
        verbose_name_plural = "Animale"
        ordering = ['ordin_sortare'] # sorteaza in functie de ordinul de sortare ales
                                     # motivul fiind faptul ca pe un site de genul
                                     # petshop, mai intai vrem sa apara caini,pisici, etc.
class Produs(models.Model):
    nume_produs = models.CharField(max_length = 200)
    descriere = models.TextField()
    # relatii foreign-key, relatie 1-Many
    categorie = models.ForeignKey(Categorie, on_delete = models.CASCADE)
    brand = models.ForeignKey(Brand, on_delete= models.CASCADE)
    # Relatie M-N
    pentru_animale = models.ManyToManyField(Animal, related_name='produse')
    def __str__(self):
        return self.nume_produs
    def get_absolute_url(self):
        return reverse("detalii_produs", kwargs={"produs_id": self.id})
    
    class Meta:
        verbose_name = "Produs"
        verbose_name_plural = "Produse"
    
class VariantaProdus(models.Model):
    TIP_VARIATIE_CHOICES = [
        ('GR', 'kg'),
        ('VL', 'ml'),
        ('BUC', 'Buc.'),
        ('DIM', 'Marime'),
        ('Culoare', 'Culoare'),
    ]
    produs = models.ForeignKey(Produs, on_delete=models.CASCADE, related_name='variante')
    tip_variatie = models.CharField (
        max_length = 10,
        choices = TIP_VARIATIE_CHOICES
    )
    valoare_variatie = models.CharField(max_length=50)
    pret = models.DecimalField(max_digits=8, decimal_places=2)
    pret_vechi = models.DecimalField(max_digits=8, decimal_places=2, blank=True, null=True)
    stoc = models.IntegerField(default = 0)
    data_adaugarii = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return f"{self.produs.nume_produs} - {self.valoare_variatie} ({self.get_tip_variatie_display()})"
    class Meta:
        verbose_name = "Varianta Produs"
        verbose_name_plural = "Variante Produse"
    
class ImagineProdus(models.Model):
    produs = models.ForeignKey(Produs, on_delete = models.CASCADE, related_name='imagini')
    varianta = models.ForeignKey(VariantaProdus, on_delete = models.CASCADE, related_name = 'imagini', null=True, blank=True)
    imagine = models.ImageField(
        upload_to='produse_imagini/',
        null=True,  
        blank=True 
    )
    este_principala = models.BooleanField(default=False)
    def __str__(self):
        return f"Imagine pentru {self.produs.nume_produs}"
    class Meta:
        verbose_name = "Imagine Produs"
        verbose_name_plural = "Imagini Produse"

class ProfilUtilizator(models.Model):
    utilizator = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profil")
    telefon = models.CharField(max_length=15, blank=True, null=True)
    tara = models.CharField(max_length=50, blank=True, null=True)
    judet = models.CharField(max_length=50, blank=True, null=True)
    oras = models.CharField(max_length=50, blank=True, null=True)
    strada_nr = models.CharField(max_length=150, blank=True, null=True)
    cod_postal = models.CharField(max_length=10, blank=True, null=True)
    cod = models.CharField(max_length = 100, blank = True, null = True)
    email_confirmat = models.BooleanField(default = False) # null = False e implicit

    def __str__(self):
        return f"Profil pentru {self.utilizator.username}"

    class Meta:
        verbose_name = "Profil Utilizator"
        verbose_name_plural = "Profiluri Utilizatori"

class IstoricVizualizare(models.Model):
    utilizator = models.ForeignKey(User, on_delete=models.CASCADE, related_name="istoric")
    produs = models.ForeignKey(Produs, on_delete = models.CASCADE)
    data_vizualizare = models.DateTimeField(auto_now = True)
    def __str__(self):
        return f"{self.utilizator} - {self.produs}"
    
class Promotii(models.Model):
    nume = models.CharField(max_length = 100)
    data_creare = models.DateTimeField(auto_now_add = True) # se seteaza o singura data la inceput
    data_expirare = models.DateTimeField()
    categorii = models.ManyToManyField(Categorie, related_name = "categorii_promotii")
    discount = models.IntegerField(help_text = "Procent reducere (ex: 20 pt 20%)")
    def __str__(self):
        return f"{self.nume} - Expira: {self.data_expirare.date()}"
    class Meta:
        verbose_name = "Promotie"
        verbose_name_plural = "Promotii"


class LogareEsuata(models.Model):
    ip = models.GenericIPAddressField()
    data = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return f"{self.ip} - la data de: {self.data}"
    class Meta:
        verbose_name = "Logare Esuata"
        verbose_name_plural = "Logari Esuate"








