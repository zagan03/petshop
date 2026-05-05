from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from .models import Categorie, Brand, Animal, Produs, Promotii
import datetime
import re 

# Formular Inregistrare

class InregistrareUserForm(UserCreationForm):
    
    # am redefinit email ca sa fie required = True 
    email = forms.EmailField (
        label = "Email", 
        required = True, 
        widget=forms.EmailInput(attrs={
            'class': 'form-control'
        })
    )
    telefon = forms.CharField(
        min_length = 10,
        max_length = 15,
        label = "Telefon",
        required = True,
        widget = forms.TextInput(attrs={
            'class': 'form-control'
        })
    )
    tara = forms.CharField(
        label = "Tara",
        required = True,
        widget = forms.TextInput(attrs={
            'class': 'form-control'
        })
    )
    judet = forms.CharField(
        label = 'Judet',
        required = True,
        widget = forms.TextInput(attrs={
            'class': 'form-control'
        })
    )
    oras = forms.CharField(
        label = 'Oras',
        required = True,
        widget = forms.TextInput(attrs={
            'class': 'form-control'
        })
    )
    strada_nr = forms.CharField(
        label = 'Strada',
        required = True,
        widget = forms.TextInput(attrs={
            'class': 'form-control'
        })
    )
    cod_postal = forms.CharField(
        label = 'Cod_Postal',
        required = True,
        widget = forms.TextInput(attrs={
            'class': 'form-control'
        })
    )
    class Meta:
        model = User
        fields = (
            "username", "first_name", "last_name", "email"
        )
    # 1) Validare Telefon - Doar Cifre
    def clean_telefon(self):
        telefon = self.cleaned_data.get('telefon')
        if telefon:
            if not telefon.isdigit():
                raise forms.ValidationError("Numarul de telefon trebuie sa contina doar cifre!")
        return telefon
    # 2) Validare Judet - Majuscula
    def clean_judet(self):
        judet = self.cleaned_data.get('judet')
        if judet:
            if not judet[0].isupper():
                raise forms.ValidationError("Prima Litera a unui Judet trebuie sa fie Majuscula.")
        return judet 
    # 3) Validare Oras - Majuscula
    def clean_oras(self):
        oras = self.cleaned_data.get('oras')
        if oras:
            if not oras[0].isupper():
                raise forms.ValidationError("Prima Litera a unui Oras trebuie sa fie Majuscula.")
        return oras
    # 4) Validare Tara - Majuscula
    def clean_tara(self):
        tara = self.cleaned_data.get('tara')
        if tara:
            if not tara[0].isupper():
                raise forms.ValidationError("Prima Litera a unei Tari trebuie sa fie Majuscula.")
        return tara
       
# Formular Autentificare
 
class CustomAuthenticationForm(AuthenticationForm):
    ramane_logat = forms.BooleanField(
        required = False,
        initial = False,
        label = 'Ramaneti logat',
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})        
    )
    
    def clean(self):        
        cleaned_data = super().clean()
        ramane_logat = self.cleaned_data.get('ramane_logat')
        return cleaned_data

    


def valideaza_majuscula(value):
    if value and not value[0].isupper():
        raise forms.ValidationError("Eroare externa: Trebuie să înceapă cu majusculă!")

def valideaza_fara_simboluri(value):
    if re.search(r'[^\w\s\-\.]', value): 
        raise forms.ValidationError("Eroare externa: Conține simboluri interzise (@, #, !).")

# Formular Filtrare Produse
class ProdusFilterForm(forms.Form):
    nume = forms.CharField(
        max_length = 200, 
        required = False, 
        label='Nume ',
        widget=forms.TextInput(attrs={
            'placeholder': 'Cauta...', 
            'class': 'form-control'
        })
        )
    categorie = forms.ModelChoiceField(
        queryset=Categorie.objects.all(),
        required=False,
        label = 'Categorie',
        widget=forms.Select(attrs={'class': 'form-control'})
        )
    brand = forms.ModelChoiceField(
        queryset=Brand.objects.all(),
        required= False,
        label = 'Brand',
        widget=forms.Select(attrs={'class': 'form-control'})
        )
    animal = forms.ModelChoiceField(
        queryset=Animal.objects.all(),
        required = False,
        label = 'Pentru Animal',
        widget=forms.Select(attrs={'class': 'form-control'})
        )
    pret_minim = forms.DecimalField(
        required = False,
        min_value = 0,
        label = 'Pret Minim (RON)',
        widget=forms.NumberInput(attrs={
            'placeholder': 'Min', 
            'class': 'form-control',
            'step': '0.5' # permite zecimale
        })
    )
    pret_maxim = forms.DecimalField(
        required = False,
        min_value = 0,
        label = 'Pret Maxim(RON)',
        widget=forms.NumberInput(attrs={
            'placeholder': 'Max', 
            'class': 'form-control',
            'step': '0.5'
        })
    )
    NR_PRODUSE_CHOICES = [
        (5, '5 pe pagina'),
        (10, '10 pe pagina'),
        (15, '15 pe pagina'),
        (20, '20 pe pagina'),
    ]
    nr_produse = forms.ChoiceField(
        required = False,
        choices = NR_PRODUSE_CHOICES,
        label = 'Produse/Pagina: ',
        initial = 5,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    
    # VALIDAREA 1 - LEN(NUME) >= 3
    def clean_nume(self):
        nume = self.cleaned_data.get('nume')
        if nume and len(nume) < 3:  # validare, produsul necesita un minim de 3 litere pentru a functiona cautarea
            raise forms.ValidationError("Introduceti minim 3 caractere")
        
        return nume
    # VALIDAREA 2 - PRET_MIN <= PRET_MAX
    def clean(self):
        cleaned_data = super().clean()
        min_p = cleaned_data.get('pret_minim')
        max_p = cleaned_data.get('pret_maxim')
        if min_p is not None and max_p is not None:
             if min_p > max_p:
                 raise forms.ValidationError("Eroare: Prețul minim este mai mare decât cel maxim!")
        return cleaned_data
    # VALIDAREA 3 - Fara pret NEGATIV
    def clean_pret_minim(self):
        pret = self.cleaned_data.get('pret_minim')
        if pret is not None and pret < 0:
            raise forms.ValidationError("Pretul nu poate fi negativ!")
        return pret
    
# Formular Contact
class ContactForm(forms.Form):
    nume = forms.CharField(
        max_length = 10,
        label = 'Nume',
        required = True,
        widget = forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nume'},)
        )
    prenume = forms.CharField(
        max_length = 10,
        label = 'Prenume',
        required = False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Prenume'})
        )
    CNP = forms.CharField(
        min_length = 13,
        max_length = 13,
        label = 'CNP',
        required = False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'CNP'})
        )
    data_nasterii = forms.DateField(
        label = 'Data_Nasterii',
        required = True,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
    email = forms.EmailField(
        label = 'Email',
        required = True,
        widget=forms.EmailInput(attrs={'class': 'form-control'})
    )
    confirmare_email = forms.EmailField(
        label='Confirmare E-mail',
        required=True,
        widget=forms.EmailInput(attrs={'class': 'form-control'})
    )
    MESAJE_CHOICES = [
        ('neselectat', 'Neselectat'),
        ('reclamatie', 'Reclamație'),
        ('intrebare', 'Întrebare'),
        ('review', 'Review'),
        ('cerere', 'Cerere'),
        ('programare', 'Programare')
    ]
    tip_mesaj = forms.ChoiceField(
        required = False,
        choices = MESAJE_CHOICES,
        label = 'Tip_Mesaj',
        initial = 'neselectat',
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    subiect = forms.CharField(
        max_length = 100,
        label = 'Subiect',
        required = True,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    minim_zile_asteptare = forms.IntegerField(
        min_value = 0,
        label = 'Minim_Zile',
        required = True,
        help_text = 'Pentru review-uri/cereri minimul de zile de asteptare trebuie setat de la 4 incolo, iar pentru cereri/intrebari de la 2 incolo. Maximul e 30 ',
        max_value = 30,   
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    mesaj = forms.CharField(
        label = 'Mesaj (te rugam sa te semnezi):', 
        required = True,
        widget=forms.Textarea(attrs={'rows': 5, 'class': 'form-control'})   
    )
    
    def clean_nume(self):
        nume = self.cleaned_data.get('nume')
        valideaza_text_corect(nume)
        valideaza_capitalizare_secundara(nume)
        return nume 
    def clean_prenume(self):
        prenume = self.cleaned_data.get('prenume')
        valideaza_text_corect(prenume)
        valideaza_capitalizare_secundara(prenume)
        return prenume
    def clean_subiect(self):
        return valideaza_text_corect(self.cleaned_data.get('subiect'))
    
    def clean_data_nasterii(self):
        data_nasterii = self.cleaned_data.get('data_nasterii')
        if data_nasterii:
            azi = datetime.datetime.now()
            varsta = azi.year - data_nasterii.year - ((azi.month, azi.day) < (data_nasterii.month, data_nasterii.day))
            if varsta < 18:
                raise forms.ValidationError('Trebuie sa ai minim 18 ani!')
        return data_nasterii
    def clean_mesaj(self):
        mesaj = self.cleaned_data.get('mesaj')
        if mesaj:
            cuvinte = re.findall(r'[a-zA-Z0-9]+', mesaj)
            lungime = len(cuvinte)
            for cuvant in cuvinte:
                if len(cuvant) > 15:
                    raise forms.ValidationError("Mesajul contine un cuvant ce are mai mult de 15 litere. ")
                if cuvant.lower().startswith(("https://","http://")):
                    raise forms.ValidationError("Mesajul nu poate contine linkuri!")
            if lungime > 100 or lungime < 5:
                raise forms.ValidationError(f'Mesajul are {lungime} cuvinte. Trebuie sa aiba intre 5 si 100.')
        return mesaj
    def clean_tip_mesaj(self):
        tip_mesaj = self.cleaned_data.get('tip_mesaj')
        if tip_mesaj == 'neselectat':
            raise forms.ValidationError('Selecteaza tipul mesajului!')
        return tip_mesaj
    
    
    def clean_subiect(self):
        subiect = self.cleaned_data.get('subiect')
        if subiect:
            cuvinte = re.findall(r'[a-zA-Z0-9]+', subiect)
            for cuvant in cuvinte:
                if cuvant.lower().startswith(("https://","http://")):
                    raise forms.ValidationError("Subiectul nu poate contine linkuri!")
            
        return subiect
    
    def clean_CNP(self):
        CNP = self.cleaned_data.get('CNP')
        if not CNP:
            return CNP
        if not CNP.isdigit():
            raise forms.ValidationError("CNP Invalid! CNP-ul poate contine doar cifre!")
        if not CNP.startswith(("1", "2")):
             raise forms.ValidationError("CNP Invalid! CNP-ul trebuie sa inceapa cu 1 sau 2.")
         
        data_valida = CNP[1:7]
        try:
            data_nasterii_cnp = datetime.datetime.strptime(data_valida, "%y%m%d")
        except ValueError:
            raise forms.ValidationError("Cifrele din CNP nu formează o dată validă (AALLZZ).")
        return CNP
    
    def clean_email(self):
        email = self.cleaned_data.get("email")
        if not email:
            return email
        domeniu = email.split('@')[-1]
        domenii_interzise = ['guerillamail.com', 'yopmail.com']
        if domeniu in domenii_interzise:
            raise forms.ValidationError("Adresele de mail temporare {domeniu} nu sunt permise!")
        return email
    
    def clean(self): # validare toate campurile
        cleaned_data = super().clean()
        # Validare 1
        email = cleaned_data.get('email')
        confirm_email = cleaned_data.get('confirmare_email')
        if email and confirm_email and email != confirm_email:
            raise forms.ValidationError("Adresele de mail nu coincid!")
        
        # Validare 2 - Semnatura
        nume = cleaned_data.get('nume')
        mesaj = cleaned_data.get('mesaj')
        
        if nume and mesaj:
            cuvinte_mesaj = re.findall(r'[a-zA-Z0-9]+',mesaj)
            if cuvinte_mesaj:
                ultimul_cuvant = cuvinte_mesaj[-1]
                if ultimul_cuvant.lower() != nume.lower():
                    raise forms.ValidationError(f"Lipseste semnatura! Adauga {nume} la sfarsitul mesajului")
        # Validare 3 - verificare minim zile sateptare
        
        tip_mesaj = cleaned_data.get('tip_mesaj')
        minim_zile_asteptare = cleaned_data.get('minim_zile_asteptare')
        if tip_mesaj in ["review", "cerere"] and not 4 <= minim_zile_asteptare <= 30:
            self.add_error('minim_zile_asteptare', f"Pentru {tip_mesaj}, perioada trebuie să fie între 4 și 30 de zile.")
        elif tip_mesaj in ["intrebare"] and not 2 <= minim_zile_asteptare <= 30:
            self.add_error('minim_zile_asteptare', f"Pentru {tip_mesaj}, perioada trebuie să fie între 4 și 30 de zile.")
        
        # Validare 4 - CNP Corespunde ziua de nastere
        CNP = cleaned_data.get("CNP")
        data_nasterii = cleaned_data.get("data_nasterii")
        if CNP and data_nasterii:
            an_cnp = int(CNP[1:3])
            luna_cnp = int(CNP[3:5])
            zi_cnp = int(CNP[5:7])
            prima_cifra = CNP[0]
            if prima_cifra in ["1", "2"]:
                an_cnp_complet = 1900 + an_cnp 
            elif prima_cifra in ["5", "6"]:
                an_cnp_complet = 2000 + an_cnp
            else:
                an_cnp_complet = 0
            if (an_cnp_complet != data_nasterii.year or 
                luna_cnp != data_nasterii.month or 
                zi_cnp != data_nasterii.day):
                self.add_error('CNP', f"Data din CNP ({zi_cnp}.{luna_cnp}.{an_cnp_complet}) nu corespunde cu Data Nașterii selectată ({data_nasterii.day}.{data_nasterii.month}.{data_nasterii.year})!")
        return cleaned_data
    
# Formular Adaugare Produs
class ProdusForm(forms.ModelForm):
    scop_produs = forms.CharField(
        label="Scopul produsului (ex: Hrana dietetica)",
        validators=[valideaza_majuscula],
        help_text="Ex: Dieta. Incepeti cu litera mare.",
        )
    ingrediente = forms.CharField(label="Ingrediente principale",
                                  validators=[valideaza_fara_simboluri],
                                  widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3})
                                )
    nume_produs = forms.CharField(
        label="Nume Produs",
        widget=forms.TextInput(attrs={'class': 'form-control'}),
        validators=[valideaza_majuscula, valideaza_fara_simboluri], 
        help_text="Numele oficial (fara simboluri, cu majuscula)."
    )
    class Meta:
        model = Produs 
        fields = ['nume_produs', 'categorie', 'brand', 'pentru_animale']
        # calculam descriere in spate
        widgets = {
            'categorie': forms.Select(attrs={'class': 'form-select'}),
            'brand': forms.Select(attrs={'class': 'form-select'}),
            'pentru_animale': forms.SelectMultiple(attrs={'class': 'form-select'}),
        }
        labels = {
            'categorie' : 'Selecteaza Categoria',
            'brand' : 'Selecteaza Brand',
            'pentru_animale' : 'Selecteaza Animalele pentru care se potriveste acest produs (Poti selecta mai multe tinand apasat CTRL + Click pe produsul dorit)'
        }
    def clean_nume_produs(self): # VALIDARE 1 - NUME PRODUS INCEPE CU MAJUSCULA
        nume_produs = self.cleaned_data.get('nume_produs')
        if nume_produs:
            if not nume_produs[0].isupper():
                raise forms.ValidationError("Numele produsului trebuie sa inceapa cu majuscula!")           
        return nume_produs
    def clean_ingrediente(self): # VALIDARE 2 - CEL PUTIN 10 CARACTERE PENTRU O DESCRIERE SERIOASA A INGREDIENTELOR
        ingrediente = self.cleaned_data.get('ingrediente')
        if ingrediente:
            if len(ingrediente) < 10 :
                raise forms.ValidationError("Introdu cel putin 10 caractere pentru descrierea ingredientelor!")
        return ingrediente
    def clean_scop_produs(self): # VALIDARE 3 : FARA CARACTERE SPECIALE
        scop = self.cleaned_data.get('scop_produs')
        caractere_nepermise = ['@', '#', '$', '~', '|']
        if scop:
            for caracter in caractere_nepermise:
                if caracter in scop:
                    raise forms.ValidationError(f"Scopul nu poate conține caracterul '{caracter}'.")
        return scop
    def clean(self): # EROARE PE TOATE CAMPURILE - AM ELIMINAT VARIANTA LENESA A USERULUI DE A COPIA NUMELE PRODUSULUI LA SCOP
        cleaned_data = super().clean()
        nume = cleaned_data.get('nume_produs')
        scop = cleaned_data.get('scop_produs')
        if nume and scop:
            if nume.lower() == scop.lower():
                self.add_error('scop_produs', "Scopul trebuie să fie o descriere, nu doar numele produsului repetat!")
        return cleaned_data


class PromotieForm(forms.ModelForm):
    MESAJE_CHOICES = [
        ('mesaj_standard.txt', 'Format Standard'),
        ('mesaj_urgent.txt', 'Format Urgent / Flash Sale'),
    ]
    mesaj_ales = forms.ChoiceField(choices = MESAJE_CHOICES, label = 'Alege formatul email-ului:')
    
    subiect = forms.CharField(max_length=100, label="Subiect Email")
    mesaj = forms.CharField(widget=forms.Textarea, label="Mesaj Custom", required=False)
    
    class Meta:
        model = Promotii
        fields = ['nume', 'data_expirare', 'categorii', 'discount']
        widgets = {
            'categorii' : forms.CheckboxSelectMultiple(),
            'data_expirare' : forms.DateInput(attrs={'type': 'date'})
        }   


        

def valideaza_text_corect(text):
    if not text:
        return text
    if not text[0].isupper():
        raise forms.ValidationError("Prima litera trebuie sa fie majuscula!")
    if not re.search(r'^[a-zA-Z\s\-]+$', text):
        raise forms.ValidationError("Eroare! Cuvintele pot contine doar litere, spatii si cratime!")
    return text 

def valideaza_capitalizare_secundara(text):
    if not text:
        return text
    # cauta spatiu/cratima urmat de litera mica
    if re.search(r'[\s\-][a-z]', text):
        raise forms.ValidationError("Fiecare nume trebuie să înceapă cu literă mare (ex: Ana-Maria).")     
    return text
            
            
 





 


        
#Cu class="form-control": Input-ul devine mare, ocupă 100% din lățime, are colțuri rotunjite, 
# o bordură fină și o umbră subtilă când dai click pe el.
#Cu class="form-select": La fel, dar special pentru dropdown-uri (<select>). Le face să arate modern.
# 1 - forms.CharField: "Vreau text."
# 2 - widget=forms.Textarea: "Dar nu pe un rând, ci într-o cutie mare."
# 3 - attrs={'rows': 5}: "Cutia să fie înaltă de 5 rânduri."
# 4 - attrs={'class': 'form-control'}: "Și îmbrac-o în haine moderne (CSS)."


