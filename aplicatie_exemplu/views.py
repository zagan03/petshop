from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponse
from django.utils import timezone
from urllib.parse import urlparse, parse_qs
from datetime import datetime, date
from .models import Produs
from django.contrib.auth.models import User
from django.db.models import Count
from .models import Categorie, ProfilUtilizator, IstoricVizualizare, Promotii, LogareEsuata
from django.core.paginator import Paginator
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import login, logout, update_session_auth_hash
from .forms import ProdusFilterForm, ContactForm, ProdusForm, InregistrareUserForm, CustomAuthenticationForm, PromotieForm
from django.core.mail import send_mail, send_mass_mail, mail_admins
from django.template.loader import render_to_string
from django.utils.html import strip_tags
import copy
import re 
import os 
import json 
import time, uuid # pentru generare stringuri unice la cod utilizator
from django.conf import settings
from django.contrib import messages
from django.contrib.sites.models import Site
from datetime import timedelta 
import logging
        
logger = logging.getLogger('django')
        
        

def register_view(request): # randeaza formular inregistrare si trimite mail confirmare
    if request.method == "POST":
        form = InregistrareUserForm(request.POST)
        if form.is_valid():
            username_ales = form.cleaned_data.get('username')
            email_ales = form.cleaned_data.get('email')
            if username_ales.lower() == 'admin':
                logger.critical(f"TENTATIVA PRELUARE SITE: Cineva incearca sa inregistreze userul 'admin'. Email: {email_ales}")
                mail_admins(
                    subject='Cineva incearca sa preia site-ul',
                    message = f'Tentativa de inregistrare cu userul admin. Adresa de email folosita: {email_ales}',
                    html_message=f"<h1 style='color:red;'>Alerta Securitate</h1><p>Cineva a incercat sa creeze contul <strong>admin</strong>.</p><p>Email: {email_ales}</p>",
                    fail_silently=False
                )
                form.add_error('username', 'Acest username este destinat adminilor.')
                return render(request, 'aplicatie_exemplu/inregistrare.html', {"form" : form})            
            user = form.save()
            cod_generat = str(uuid.uuid4())
            ProfilUtilizator.objects.create(
                utilizator = user,
                telefon = form.cleaned_data['telefon'],
                tara = form.cleaned_data['tara'],
                judet = form.cleaned_data['judet'],
                oras = form.cleaned_data['oras'],
                strada_nr = form.cleaned_data['strada_nr'],
                cod_postal = form.cleaned_data['cod_postal'],
                cod = cod_generat,
            )
            try:
                messages.info(request, "Verifica mail-ul pentru confirmare!")
                trimite_mail_confirmare(user, cod_generat)
            except Exception as e:
                print(f"Eroare la trimitere mail: {e}")
                logger.error("Nu s-a putut trimite mail-ul")
                messages.error(request, "A aparut o eroare la trimiterea mail-ului. Contacteaza suportul.")
            return redirect('login')
    else:
        form = InregistrareUserForm()
        logger.warning("Incercare de creare cont cu date invalide.")
    return render(request, 'aplicatie_exemplu/inregistrare.html', {"form": form})
            
def custom_login_view(request):
    if request.method == "POST":
        form = CustomAuthenticationForm(data = request.POST, request = request)
        if form.is_valid():
            user = form.get_user()
            if hasattr(user, "profil") and not user.profil.email_confirmat: # am folosit hasattr pentru a evita eroare in cazul adminului
                form.add_error(None, "Nu te poti loga pana nu confirmi mail-ul!")
                return render(request, "aplicatie_exemplu/login.html", {"form" : form})
            login(request, user)
            logger.info(f"Utilizatorul {user.username} s-a logat cu succes.")
            try:
                profil = user.profil # profil e numele pentru utilizator din models
                date_sesiune = {
                    'nume_complet': f"{user.first_name} {user.last_name}",
                    'email' : user.email,
                    'telefon': profil.telefon,
                    'tara': profil.tara,
                    'oras': profil.oras,
                    'judet': profil.judet,
                    'strada_nr' : profil.strada_nr,
                    'cod_postal' : profil.cod_postal       
                }
            except:
                date_sesiune = {}
            request.session['date_utilizator'] = date_sesiune
            if not form.cleaned_data.get('ramane_logat'):
                request.session.set_expiry(0)
            else:
                request.session.set_expiry(24*60*60) # o zi = 24 de ore * 60 minute * 60 secunde
            return redirect('profil')
        else:
            logger.warning(f"Logare esuata pentru userul: {request.POST.get('username')}")
            ip_utilizator = get_ip(request)
            LogareEsuata.objects.create(ip = ip_utilizator)
            acum = timezone.now()
            limita_timp = acum - timedelta(minutes = 2)
            nr_greseli = LogareEsuata.objects.filter(ip=ip_utilizator, data__gte=limita_timp).count()
            if nr_greseli >= 3:
                nume_suspect = request.POST.get('username', 'Necunoscut')
                logger.critical(f"ALERTA SECURITATE: 3 incercari esuate de la IP {ip_utilizator} pentru user {nume_suspect}")
                messages.warning(request, "Ai incercat sa te loghezi de prea multe ori! Te rugam sa astepti cateva minute inainte de a incerca din nou!")
                subiect = "Logari suspecte"
                mesaj_text = f"Userul {nume_suspect} de pe ip-ul {ip_utilizator} a incercat sa se logheze de 3 ori in 2 minute."
                mesaj_html = f"""
                <h1 style = "color: red;">Logari suspecte</h1>
                <p>Username incercat: <strong>{nume_suspect}</strong></p>
                <p> IP: {ip_utilizator}</p>
                <p>Data: {acum}</p>
                """
                mail_admins(
                    subject = subiect,
                    message = mesaj_text,
                    html_message = mesaj_html,
                    fail_silently=False
                )
    else:
        form = CustomAuthenticationForm()
    return render(request, 'aplicatie_exemplu/login.html', {'form': form})

def logout_view(request):
    logout(request)
    messages.info(request, "Te-ai delogat cu succes, te asteptam inapoi!")
    return redirect('login') # aici e home
    
def profil(request):
    date_din_sesiune = request.session.get('date_utilizator', {})
    
    return render(request, 'aplicatie_exemplu/profil.html', {'info': date_din_sesiune})

def change_password_view(request):
    if request.method == "POST":
        form = PasswordChangeForm(user = request.user, data = request.POST)
        if form.is_valid():
            form.save()
            update_session_auth_hash(request, request.user) # nu delogheaza utilizatorul la schimbarea parolei
            messages.success(request, 'Parola a fost actualizata')
            return redirect('index')
        else:
            messages.error(request, 'Exista erori la alegerea parolei.')
    else:
        form = PasswordChangeForm(user = request.user)
    return render(request, 'aplicatie_exemplu/schimba_parola.html', {'form': form})

def trimite_mail_confirmare(user, cod): # trimite efectiv mailul si il creeaza
    subiect = "Confirmare creare cont Petshop"
    try:
        obj_site = Site.objects.get_current()
        domeniu = obj_site.domain
    except:
        domeniu = '127.0.0.1:8000'
        
    url_imagine = "https://i.imgur.com/FdYPcC1.png"
    context = {
        'nume': user.last_name,
        'prenume': user.first_name,
        'username': user.username,
        'cod': cod,
        'logo_url': url_imagine,
    }
    html_content = render_to_string('aplicatie_exemplu/template_mail.html', context)
    plain_message = strip_tags(html_content) # versiune de text plain
    send_mail(
        subject = subiect,
        message = plain_message,
        from_email = settings.EMAIL_HOST_USER,
        recipient_list=[user.email],
        html_message = html_content
    )
    
def confirma_mail(request, cod):
    try:
        user_profile = ProfilUtilizator.objects.get(cod=cod)
        user_profile.cod = "" # stergem codul ca sa nu confirmam de mai multe ori
        user_profile.email_confirmat = True 
        user_profile.save()
        mesaj = "Felicitari! Adresa de mail a fost confirmata. Acum te poti loga."
        succes = True 
    except ProfilUtilizator.DoesNotExist:
        mesaj = "Codul de confirmare e invalid sau a expirat."
        succes = False
    return render(request, "aplicatie_exemplu/confirmare_reusita.html", {"mesaj" : mesaj, "succes": succes})


def creare_promotie(request):
    if request.method == 'POST':
        form = PromotieForm(request.POST)
        if form.is_valid():
            promotie = form.save() # salveaza datele in baza de date
            K = 2
            logger.debug(f"A inceput calculul pentru promotie: K={K}, N=5")
            mesaje_de_trimis = []
            nume_fisier = form.cleaned_data['mesaj_ales']
            text_custom = form.cleaned_data['mesaj']
            categorii_promotie = promotie.categorii.all()
            useri_deja_procesati = set()
            for categorie in categorii_promotie:
                # se duce pe userul Ion, apoi pe istoricul lui, face filtrarea pe categoria curenta, iar mai apoi numara
                # istoricul lui Ion, adica cate produse are in istoric pe categoria respectiva
                useri_interesati = User.objects.filter( 
                    istoric__produs__categorie = categorie # ia toti userii care au in istoric cel putin un produs din categoria curenta
                ).annotate( # adauga coloana nr_viz langa fiecare user
                    nr_viz = Count('istoric') # numara cate produse din categoria curenta au vizualizat
                ).filter(
                    nr_viz__gte=K
                ).distinct()
                if useri_interesati:
                    context = {
                        'nume' : form.cleaned_data['nume'],
                        'subiect' : form.cleaned_data['subiect'],
                        'mesaj' : text_custom,
                        'categorii' : promotie.categorii.all(),
                        'data_expirare' : promotie.data_expirare,
                        'discount' : promotie.discount,
                    } #iau fisierul txt il completez cu datele din formular salvate in context si il salvez in continut_mail 
                    
                    # trimitere mass mail
                    continut_mail = render_to_string(f'aplicatie_exemplu/{nume_fisier}', context)
                    subiect_mail = f"Oferta la {categorie.nume_categorie}: {form.cleaned_data['subiect']}"
                    expeditor = settings.EMAIL_HOST_USER
                    for user in useri_interesati:
                        if user.id in useri_deja_procesati:
                            continue
                        useri_deja_procesati.add(user.id)
                        # mesaj individual pentru fiecare user deoarece daca trimitem un singur mesaj pentru
                        # toti destinatarii, fiecare destinatar va vedea adresa celorlalti 
                        mesaj = (subiect_mail, continut_mail, expeditor, [user.email])
                        mesaje_de_trimis.append(mesaj)

            if mesaje_de_trimis:
                send_mass_mail(tuple(mesaje_de_trimis), fail_silently=False) # transforma lista de tuple in tuplu de tuple
                messages.success(request, f"Promotia a fost trimisa către {len(mesaje_de_trimis)} utilizatori!")
            else:
                messages.warning(request, "Nu exista utilizatori cu email confirmat pentru a trimite promotia.")

            return redirect('index')
    else:
        # bifam toate categoriile initial 
        toate_categoriile = Categorie.objects.all()
        form = PromotieForm(initial = {'categorii': toate_categoriile})
    return render(request, 'aplicatie_exemplu/formular_promotie.html', {'form' : form})
        

def detalii_produs(request, produs_id):
    produs = get_object_or_404(
        Produs.objects.select_related('categorie', 'brand').prefetch_related('variante', 'imagini', 'pentru_animale'), 
        id=produs_id
    )
    messages.debug(request, f"DEBUG: Produs incarcat: {produs.nume} (Stoc : {produs.stoc} buc).")
    imagine = produs.imagini.filter(este_principala=True).first()
    if not imagine:
        imagine = produs.imagini.all().first()
    produs.imagine_de_afisat = imagine
    # ISTORIC
    produse_istoric = []
    if request.user.is_authenticated:
        IstoricVizualizare.objects.update_or_create ( # daca produsul deja exista se updateaza doar data
            utilizator = request.user,
            produs = produs,
            defaults={'data_vizualizare': timezone.now()} # schimba doar campul din defaults daca intra pe update
        )
        N = 5 # numarul de obiecte salvate
        istoric_vizualizare = IstoricVizualizare.objects.filter(utilizator = request.user).order_by('-data_vizualizare')
        if istoric_vizualizare.count() > N:
            id_de_pastrat = istoric_vizualizare[:N].values_list('id', flat = True) # flat transforma din tuplu in lista aici
            IstoricVizualizare.objects.filter(utilizator=request.user).exclude(id__in=id_de_pastrat).delete()   
        vizualizari = IstoricVizualizare.objects.filter(utilizator = request.user).order_by('-data_vizualizare')
            # le exclude din stergere pe cele mai noi
        for viz in vizualizari:
            produse_istoric.append(viz.produs)
    context = {
            'produs' : produs,
            'istoric' : produse_istoric,
        }
    return render(request, 'aplicatie_exemplu/detalii_produs.html', context)
  
def index(request):
    log_acces(request)
    return render(request, 'aplicatie_exemplu/index.html')


def despre(request):
    log_acces(request)
    return render(request, 'aplicatie_exemplu/despre.html' )
def contact(request):
    log_acces(request)
    
    mesaj_succes = None
    if request.method == "POST":
        form = ContactForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            
            data_nasterii = data['data_nasterii']
            azi = date.today()
            ani = azi.year - data_nasterii.year
            luni = azi.month - data_nasterii.month
            
            if azi.day < data_nasterii.day:
                luni -= 1
            if luni < 0:
                ani -= 1
                luni += 12
            data['varsta'] = f"{ani} ani și {luni} luni"
            logger.debug(f"Date contact prelucrate: Ani={ani}, Luni={luni}")
            # Preprocesare 2 - curatare spatii 
            mesaj = data['mesaj']
            mesaj = mesaj.replace('\n', ' ').replace('\r', '') # newline-urile devin spatii
            mesaj = re.sub(r'\s+', ' ', mesaj) # spatiile multiple devin unul singur
            # Preprocesare 3 - majuescule dupa punctutatii
            def mareste_litera(match):
                return match.group(0).upper()
            mesaj = re.sub(r'[.?!]+\s*[a-z]', mareste_litera, mesaj) # cauta finalul unei propozitii urmat de o litera mica, si apeleaza functia mareste_litera 
            messages.debug(request, mesaj) 
            data['mesaj'] = mesaj
            # Preprocesare 4 - Urgent
            tip = data['tip_mesaj']
            zile = data['minim_zile_asteptare']
            este_urgent = False
            if tip in ['review', 'cerere'] and zile == 4:
                este_urgent = True
            elif tip == 'intrebare' and zile == 2:
                este_urgent = True
            data['urgent'] = este_urgent

            if 'confirmare_email' in data:
                del data['confirmare_email']
            ip_client = get_ip(request)
            data['ip_utilizator'] = ip_client
            data['data_ora_sosire'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            timestamp_curent = str(int(time.time()))
            nume_fisier = f"mesaj_{timestamp_curent}"
            if este_urgent:
                nume_fisier += "_urgent"
            nume_fisier += ".json"
            cale_folder = os.path.join(settings.BASE_DIR, 'aplicatie_exemplu', 'mesaje')
            if not os.path.exists(cale_folder):
                os.makedirs(cale_folder)
            cale_completa = os.path.join(cale_folder, nume_fisier)
            try:
                with open(cale_completa, 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=4)
                mesaj_succes = f"Multumim! {data['nume']}! Mesajul tau a fost primit!"
                logger.info(f"Mesaj nou de contact salvat de la {data['nume']}")
                form = ContactForm()
            except Exception as e: #
                logger.error(f"Eroare la salvarea fisierului JSON in contact: {str(e)}")
                html_eroare = f"""
                <div style="background-color: red; color: white;">
                    <h1>Eroare la Salvare Fisier Contact</h1>
                    <p><strong>Mesajul erorii:</strong> {str(e)}</p>
                    <p>Cale incercata: {cale_completa}</p>
                    <p>Data: {datetime.now()}</p>
                </div>
                """
                mail_admins(
                    subject="Eroare Critica - Formular Contact",
                    message=f"A aparut o eroare la salvarea mesajului de contact: {str(e)}",
                    html_message=html_eroare,
                    fail_silently=False
                )
                mesaj_succes = "Ne pare rau, a aparut o eroare interna."                  
    else:
        form = ContactForm()
    return render(request,
                  'aplicatie_exemplu/contact.html',
                  {'form' : form, 
                   'mesaj_succes': mesaj_succes})
    
def adaugare_produs(request):
    if request.method == "POST":
        form = ProdusForm(request.POST)
        if form.is_valid():
            produs = form.save(commit = False) # nu baga produsul inca in DB
            scop = form.cleaned_data['scop_produs']
            ingr = form.cleaned_data['ingrediente']
            produs.descriere = f"Acest produs este recomandat ca {scop}. Are la baza urmatoarele ingrediente: {ingr}."
            produs.save()
            form.save_m2m()
            return redirect('lista_produse')
    else:
        form = ProdusForm()
    return render(request, 'aplicatie_exemplu/adaugare_produs.html', {"form" : form})
        

RO_ZILE = [
    "Luni", "Marți", "Miercuri", "Joi", "Vineri", "Sâmbătă", "Duminică" 
    ]
RO_LUNI = [
    "Ianuarie", "Februarie", "Martie", "Aprilie", "Mai", "Iunie",
    "Iulie", "August", "Septembrie", "Octombrie", "Noiembrie", "Decembrie"
    ]

def afis_data(mod = None):
    """
    parametru doar 'zi' -> data si ora
    parametru doar 'timp' -> doar ora
    altfel/None -> data si ora
    """
    now = timezone.localtime()
    zi_sapt = RO_ZILE[now.weekday()]
    luna = RO_LUNI[now.month - 1]
    data_str = f"{zi_sapt}, {now.day}, {luna} {now.year}"
    ora_str = now.strftime("%H:%M:%S")
    
    if mod == "zi":
        continut = f"<p><strong>Data:</strong> {data_str}</p>"
    elif mod == "timp":
        continut = f"<p><strong>Ora:</strong>{ora_str}</p>"
    else:
         continut = (
            f"<p><strong>Data:</strong> {data_str}</p>"
            f"<p><strong>Ora:</strong> {ora_str}</p>"
        )
    return f"""
    <section>
  <h2>Data și ora</h2>
  {continut}
</section>  
"""


def info(request):
    log_acces(request)
    data_param = request.GET.get("data")
    print("data_param =", data_param)  
    sectiune = afis_data(data_param) if "data" in request.GET else ""
    parametrii_get = request.GET
    nr_parametri = len(parametrii_get)
    nume_parametri = list(parametrii_get.keys())
    
    if nr_parametri > 0:
        nume_str = ", ".join(nume_parametri)
    else:
        nume_str = "Niciunul"
    sectiune_parametri = f"""
    <section>
    <h2>Parametrii: </h2>
    <p>Numarul total de parametri primiti: <strong> {nr_parametri} </strong></p>
    <p> Numele parametrilor: <strong>{nume_str}</strong> </p>   
    </section>
    """
    context = {
        'sectiune': sectiune,
        'sectiune_parametri': sectiune_parametri
    }
    return render(request, 'aplicatie_exemplu/info.html', context)


def afisare_categorie(request, nume_categorie):
    categorie_curenta = get_object_or_404(Categorie, nume_categorie = nume_categorie)
    queryset = Produs.objects.filter(categorie=categorie_curenta)
    
    # initializare formular
    if not request.GET:
        form = ProdusFilterForm(initial={'categorie': categorie_curenta})
    else:
        form = ProdusFilterForm(request.GET)
        
    produse_pe_pagina = 5
    mesaj_repaginare = None
        
    if form.is_valid():
        data = form.cleaned_data
        categorie_din_formular = data.get('categorie')
        if categorie_din_formular and categorie_din_formular != categorie_curenta:
            form.add_error(None, "Eroare de securitate: Nu aveți voie să schimbați categoria manual pe această pagină!")
            data['categorie'] = categorie_curenta
        # Filtrare Nume
        if data.get('nume'):
            queryset = queryset.filter(nume_produs__icontains=data['nume'])
            
        # Filtrare Brand
        if data.get('brand'):
            queryset = queryset.filter(brand=data['brand'])
                        
        # Filtrare Pret Minim
        if data.get('pret_minim'):
            queryset = queryset.filter(variante__pret__gte=data['pret_minim']).distinct()
            
        # Filtrare Pret Maxim
        if data.get('pret_maxim'):
            queryset = queryset.filter(variante__pret__lte=data['pret_maxim']).distinct()
            
        # Filtrare Nr produse per pagina
        if data.get('nr_produse'):
            produse_pe_pagina = int(data['nr_produse'])
        valoare_anterioara = request.session.get('paginare_anterioara', 5)
        if 'nr_produse' in request.GET and produse_pe_pagina != valoare_anterioara:
            mesaj_repaginare = "Atenție: Deoarece ai schimbat numărul de produse pe pagină, este posibil să fi sărit peste unele produse sau să le vezi dublate."
        request.session['paginare_anterioara'] = produse_pe_pagina
            

    
    sortare = request.GET.get("sort")   
    if sortare == "d":
        queryset = queryset.order_by("-nume_produs")
    else:
        queryset = queryset.order_by("nume_produs")
        
    paginator = Paginator(queryset, produse_pe_pagina)
    numar_pagina = request.GET.get('page')
    page_obj = paginator.get_page(numar_pagina)
            # 5. Afișare (Procesare per produs)
    for produs in page_obj: # itereaza prin lista de obiecte (echivalent  cu for produs in page_obj.object_list)
        variante_posibile = produs.variante.all()
        
        # Dacă formularul e valid, filtram variantele afisate
        if form.is_valid():
            if form.cleaned_data.get('pret_minim'):
                 variante_posibile = variante_posibile.filter(pret__gte=form.cleaned_data['pret_minim'])
            if form.cleaned_data.get('pret_maxim'):
                 variante_posibile = variante_posibile.filter(pret__lte=form.cleaned_data['pret_maxim'])
        varianta_de_afisat = variante_posibile.order_by('pret').first() # ordonam variantele si o afisam pe prima
        if not varianta_de_afisat: 
             varianta_de_afisat = produs.variante.order_by('pret').first()
        produs.cea_mai_ieftina_varianta = varianta_de_afisat

        # --- B. LOGICA IMAGINII ---
        imagine = produs.imagini.filter(este_principala=True).first()
        if not imagine:
            imagine = produs.imagini.all().first()
        produs.imagine_de_afisat = imagine
    context = {
        'page_obj': page_obj,
        'categorie_curenta' : categorie_curenta, 
        'sortare_activa': sortare,
        'mesaj_repaginare': mesaj_repaginare,
        'form' : form,
    }
    return render(request, 'aplicatie_exemplu/produse.html', context)
    

def lista_produse(request):
    
    queryset = Produs.objects.select_related('categorie', 'brand').prefetch_related('variante', 'imagini', 'pentru_animale').all()
    form = ProdusFilterForm(request.GET)
    
    produse_pe_pagina = 5
    mesaj_repaginare = None
    
    if form.is_valid():
        data = form.cleaned_data
        # Filtrare Nume
        if data.get('nume'):
            queryset = queryset.filter(nume_produs__icontains=data['nume'])
            
        # Filtrare Categorie
        if data.get('categorie'):
            queryset = queryset.filter(categorie=data['categorie'])
            
        # Filtrare Brand
        if data.get('brand'):
            queryset = queryset.filter(brand=data['brand'])
            
        # Filtrare Animal
        if data.get('animal'):
            queryset = queryset.filter(pentru_animale=data['animal'])
            
        # Filtrare Pret Minim
        if data.get('pret_minim'):
            queryset = queryset.filter(variante__pret__gte=data['pret_minim']).distinct()
        # Filtrare Pret Maxim
        if data.get('pret_maxim'):
            queryset = queryset.filter(variante__pret__lte=data['pret_maxim']).distinct()
        # Filtrare Nr produse per pagina
        if data.get('nr_produse'):
            produse_pe_pagina = int(data['nr_produse'])
        valoare_anterioara = request.session.get('paginare_anterioara', 5)
        if 'nr_produse' in request.GET and produse_pe_pagina != valoare_anterioara:
            mesaj_repaginare = "Atenție: Deoarece ai schimbat numărul de produse pe pagină, este posibil să fi sărit peste unele produse sau să le vezi dublate."
        request.session['paginare_anterioara'] = produse_pe_pagina
            
        

    # 3. Sortare
    sortare = request.GET.get("sort")
    if sortare == "d":
        queryset = queryset.order_by("-nume_produs")
    else:
        queryset = queryset.order_by("nume_produs")

    # 4. Paginare
    paginator = Paginator(queryset, produse_pe_pagina) 
    numar_pagina = request.GET.get('page')
    page_obj = paginator.get_page(numar_pagina)
    
     # 5. Afișarafisaree (Procesare per produs)
    for produs in page_obj:
        variante_posibile = produs.variante.all()
        # daca formularul e valid, filtram variantele afisate
        if form.is_valid():
            if form.cleaned_data.get('pret_minim'):
                 variante_posibile = variante_posibile.filter(pret__gte=form.cleaned_data['pret_minim'])
            if form.cleaned_data.get('pret_maxim'):
                 variante_posibile = variante_posibile.filter(pret__lte=form.cleaned_data['pret_maxim'])
        varianta_de_afisat = variante_posibile.order_by('pret').first() # ordonam variantele si o afisam pe prima
        if not varianta_de_afisat: 
             varianta_de_afisat = produs.variante.order_by('pret').first()
        produs.cea_mai_ieftina_varianta = varianta_de_afisat

        # logica imagine
        imagine = produs.imagini.filter(este_principala=True).first()
        if not imagine:
            imagine = produs.imagini.all().first()
        produs.imagine_de_afisat = imagine 
        
    # 6. Context
    context = {
        "page_obj": page_obj,
        "form": form,               # trimite formularul
        "sortare_activa": sortare,  # trimite sortarea
        "mesaj_repaginare": mesaj_repaginare

    }
    return render(request, 'aplicatie_exemplu/produse.html', context)
    

def get_ip(request):
    req_headers = request.META
    str_lista_ip = request.META.get('HTTP_X_FORWARDED_FOR')
    if str_lista_ip:
        return str_lista_ip.split(',')[-1].strip()
    else:
        return request.META.get('REMOTE_ADDR')

LOG_ACCESARI = []
def log_acces(request):
    global LOG_ACCESARI
    ip = get_ip(request)
    url_complet = request.build_absolute_uri() # ne da url-ul complet
    acces = Accesare(ip_client = ip, url = url_complet, data = datetime.now())
    LOG_ACCESARI.append(acces)

def log(request):
    log_acces(request)
    log_curent = copy.deepcopy(LOG_ACCESARI) # folosim deepcopy pentru siguranta, cloneaza absolut tot
    k = len(log_curent)    
    html_nr_accesari = ""
    html_detalii_accesari = ""
    accesari = request.GET.get("accesari")
    if accesari == "nr":
        html_nr_accesari = f"<p>Numarul total de accesari este: {k} </p>"
    elif accesari == "detalii":
        lista_detalii = []
        for acces in log_curent:
            data_formatata = acces.data("%A, %d %B %Y, ora %H:%M:%S")
            lista_detalii.append(f"<li>Accesare ID {acces.id} - {data_formatata}</li>")
            lista_string = "\n".join(lista_detalii)
            html_detalii_accesari = f"""
            <section>
                <h2>Detalii accesari</h2>
                <ul>
                    {lista_string}
                </ul>
            </section>
            """



    dubluri = request.GET.get("dubluri")
    afisare_dubluri = dubluri == "true"
    iduri_brute = request.GET.getlist("iduri")
    iduri_de_afisat = procesare_iduri(iduri_brute, afisare_dubluri)
    param_tabel = request.GET.get("tabel")
    

    contor_pagini = {}
    for acces in log_curent:
        pagina = acces.pagina()
        if not pagina:
            continue 
        contor_pagini[pagina] = contor_pagini.get(pagina, 0) + 1
    pagina_max = ""
    pagina_min = ""
    html_statistici = ""
    if contor_pagini: 
        pagina_max = max(contor_pagini, key = lambda cheie : contor_pagini.get(cheie))
        pagina_min = min(contor_pagini, key = lambda cheie : contor_pagini.get(cheie))
        html_statistici = f"""
        <section style="margin-top: 20px; background: #fafafa; padding: 15px; border: 1px solid #eee;">
        <h2> Statistici accesari: </h2>
        <p><strong>Cea mai accesata pagina: {pagina_max} (de {contor_pagini.get(pagina_max)} ori)</strong> </p>
        <p><strong>Cea mai putin accesata pagina: {pagina_min} (de {contor_pagini.get(pagina_min)} ori)</strong> </p>
        </section>
        """
    accesari_de_afisat = []
    mesaj_eroare = ""
    if iduri_de_afisat:
        log_dict = {acces.id: acces for acces in log_curent}
        for id_cautat in iduri_de_afisat:
            acces_gasit = log_dict.get(id_cautat)
            if acces_gasit:
                accesari_de_afisat.append(acces_gasit)
    else:
        ultimele_str = request.GET.get("ultimele")
        if ultimele_str is None:
            accesari_de_afisat = log_curent # cand nu avem parametrul ultimele, afisam tot
        else: # cand avem parametrul ultimele
            try:
                n = int(ultimele_str)
                if n < 0:
                    return HttpResponse("Eroare: 'ultimele' trebuie sa fie un numar pozitiv.", status=400)
                if n > k: # se cer mai multe decat exista
                    accesari_de_afisat = log_curent
                    mesaj_eroare = f"<p style='color:red;'>Exista doar {k} accesari fata de {n} accesari cerute</p>"
                else: # se cer 'n' acccesari
                    accesari_de_afisat = log_curent[-n:]
            except(ValueError, TypeError):
                return HttpResponse("Eroare: 'ultimele' trebuie sa fie un numar intreg.", status=400)
            
        accesari_de_afisat.reverse()
    lista_html = ""
    if param_tabel:
        if param_tabel == "tot":
            coloane_de_afisat = ["id", "ip_client", "url", "pagina", "data", "parametri"]
        else:
            coloane_de_afisat = param_tabel.split(',')
        lista_html = "<table border='1' style='width:100%; border-collapse: collapse; margin-top: 20px;'>"
        lista_html += "<thead><tr style='background: #eee;'>"
        for nume_coloana in coloane_de_afisat:
            lista_html += f"<th>{nume_coloana.strip().capitalize()}</th>"
        lista_html += "</tr></thead>"
        lista_html += "<tbody>"
        for acces in accesari_de_afisat:
            lista_html += "<tr>"
            for nume_coloana in coloane_de_afisat:
                nume_coloana_curat = nume_coloana.strip()   
                valoare_celula = ""
                if nume_coloana_curat == "id":
                    valoare_celula = acces.id
                elif nume_coloana_curat == "ip_client":
                    valoare_celula = acces.ip_client
                elif nume_coloana_curat == "url":
                    valoare_celula = acces.url()
                elif nume_coloana_curat == "pagina":
                    valoare_celula = acces.pagina()
                elif nume_coloana_curat == "data":
                    valoare_celula = acces.data("%Y-%m-%d %H:%M")
                elif nume_coloana_curat == "parametri":
                    valoare_celula = acces.lista_parametri()
                else:
                    valoare_celula = f"Coloana '{nume_coloana_curat}' invalidă"
                lista_html += f"<td style='padding: 5px; vertical-align: top;'>{valoare_celula}</td>"
            lista_html += "</tr>"
        lista_html += "</tbody>"
        
        lista_html += "</table>"    
    else:    
        html_items = []
        for acces in accesari_de_afisat:
                now = acces.data_acces 
                zi_sapt = RO_ZILE[now.weekday()]
                luna = RO_LUNI[now.month - 1]
                data_str = f"{zi_sapt}, {now.day} {luna} {now.year}"
                ora_str = now.strftime("%H:%M:%S")
                data_completa = f"{data_str}, ora {ora_str}"
                html_items.append(f"""
                        <div style='border: 1px solid #ccc; margin: 10px; padding: 10px; background: #f9f9f9;'>
                        <p><strong>ID:</strong> {acces.id}</p>
                        <p><strong>Data:</strong> {data_completa}</p>
                        <p><strong>IP:</strong> {acces.ip_client}</p>
                        <p><strong>URL:</strong> {acces.url()}</p>
                        <p><strong>Pagina:</strong> {acces.pagina()}</p>
                        <p><strong>Parametri:</strong> {acces.lista_parametri()}</p>
                    </div>
                                    """)
        lista_html = "\n".join(html_items)
    html_final = f"""
                <!doctype html>
                <html lang="ro">
                <head>
                <meta charset="utf-8">
                <title>Log Accesări</title>
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 20px; }}
                    h1 {{ color: #333; }}
                </style>
                </head>
                <body>
                <h1>Log Accesări</h1>
                {html_nr_accesari} 
                {html_detalii_accesari}
                <p>Total accesari inregistrate: {k}</p>
                {mesaj_eroare}
                <hr>
                {lista_html} {html_statistici}
                </body>
                </html>
                """
    context = {
        'k': k,
        'html_nr_accesari': html_nr_accesari,
        'html_detalii_accesari': html_detalii_accesari,
        'mesaj_eroare': mesaj_eroare,
        'lista_html': lista_html,
        'html_statistici': html_statistici,
    }
    #return HttpResponse(html_final)
    return render(request, 'aplicatie_exemplu/log.html', context)
        
def procesare_iduri(lista_bruta, permite_dubluri):
    lista_finala_stringuri = []
    if permite_dubluri:
        for element_compus in lista_bruta:
            id_uri_individuale = element_compus.split(',')
            lista_finala_stringuri.extend(id_uri_individuale)
    else:
        set_vazute = set()
        for element_compus in lista_bruta:
                id_uri_individuale = element_compus.split(',')
                for id_str in id_uri_individuale:
                    if id_str not in set_vazute:
                        lista_finala_stringuri.append(id_str)
                        set_vazute.add(id_str)
    lista_finala_int = []
    for id_str in lista_finala_stringuri:
        try:
            id_numar = int(id_str)
            lista_finala_int.append(id_numar)
        except(ValueError, TypeError):
            pass
    return lista_finala_int
    
# Cerinta 5

class Accesare:
    id_counter = 0
    def __init__(self, ip_client = None, url = None, data = None):
        Accesare.id_counter += 1
        self.id = Accesare.id_counter
        self.ip_client = ip_client
        self.url_str = url 
        self.data_acces = data or datetime.now()
        
    def lista_parametri(self):
        if not self.url_str:
            return []
        
        query = urlparse(self.url_str).query
        params = parse_qs(query)
        return [(k, v[0] if v else None) for k,v in params.items()]
    def url(self):
        return self.url_str or ""
    def data(self, fmt="%Y-%m-%d %H:%M:%S"):
        return self.data_acces.strftime(fmt) # formateaza time intr-un string
    def pagina(self):
        if not self.url_str:
            return None 
        return urlparse(self.url_str).path




