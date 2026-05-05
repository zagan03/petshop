from .views import get_ip 
from .models import Categorie
def ip_processor(request):
    return {'ip_client' : get_ip(request)}
def categorii_processor(request):
    toate_categoriile = Categorie.objects.all()
    return {'meniu_categorii' : toate_categoriile }