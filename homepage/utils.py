"""
Utilitaires pour l'app homepage.
Contient les fonctions de géocodage, calcul de distance et estimation.
"""

import math
from decimal import Decimal
import urllib.request
import urllib.parse
import json


def calculer_distance(lat1, lon1, lat2, lon2):
    """
    Calcule la distance en km entre deux points GPS.
    Utilise la formule de Haversine.
    """
    R = 6371  # Rayon de la Terre en km
    
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)
    
    a = math.sin(delta_lat / 2) ** 2 + \
        math.cos(lat1_rad) * math.cos(lat2_rad) * \
        math.sin(delta_lon / 2) ** 2
    
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    return R * c


def geocoder_adresse(adresse):
    """
    Géocode une adresse en coordonnées GPS.
    Utilise l'API Nominatim (OpenStreetMap) - gratuite.
    
    Returns:
        dict avec 'lat', 'lon', 'display_name' ou None si échec
    """
    if not adresse:
        return None
    
    try:
        # Construire l'URL de l'API Nominatim
        base_url = "https://nominatim.openstreetmap.org/search"
        params = {
            'q': adresse,
            'format': 'json',
            'limit': 1,
            'countrycodes': 'tn',  # Limiter à la Tunisie
        }
        
        url = f"{base_url}?{urllib.parse.urlencode(params)}"
        
        # Créer la requête avec un User-Agent (requis par Nominatim)
        request = urllib.request.Request(
            url,
            headers={'User-Agent': 'BuildSmart/1.0'}
        )
        
        with urllib.request.urlopen(request, timeout=5) as response:
            data = json.loads(response.read().decode())
            
            if data:
                result = data[0]
                return {
                    'lat': float(result['lat']),
                    'lon': float(result['lon']),
                    'display_name': result.get('display_name', ''),
                }
    
    except Exception as e:
        print(f"Erreur géocodage: {e}")
    
    return None


def estimer_projet(devis):
    """
    Estime le coût et la durée d'un projet de construction.
    Utilise le module AI pour une estimation précise.
    Adapté pour la Tunisie avec gouvernorats et TND.
    
    Args:
        devis: Instance de DevisRequest
        
    Returns:
        dict avec 'cout_min', 'cout_max', 'duree_jours', 'nb_ouvriers'
    """
    try:
        # Utiliser le module AI
        from ai_module.estimator import estimer_projet_construction
        
        # Utiliser le gouvernorat s'il existe, sinon le code postal
        localisation = getattr(devis, 'gouvernorat', None) or devis.code_postal
        
        # type_projet est maintenant une chaîne de caractères (compatible avec le dataset ML)
        type_projet_str = devis.type_projet if isinstance(devis.type_projet, str) else str(devis.type_projet)
        
        result = estimer_projet_construction(
            surface=devis.surface,
            type_projet=type_projet_str,  # Passer directement la chaîne
            niveau_finition=devis.niveau_finition,
            code_postal=localisation,  # Accepte gouvernorat ou code postal
            nombre_etages=devis.nombre_etages,
            services=list(devis.services_demandes.all()),
        )
        
        return {
            'cout_min': result['cout_min'],
            'cout_max': result['cout_max'],
            'duree_jours': result['duree_jours'],
            'nb_ouvriers': result['nb_ouvriers'],
        }
        
    except Exception as e:
        print(f"Erreur estimation AI: {e}")
        # Fallback sur estimation simple
        return _estimation_simple(devis)


def _estimation_simple(devis):
    """Estimation de secours si le module AI échoue"""
    
    surface = devis.surface
    
    # Prix de base au m² selon le type de projet (TND)
    prix_m2_base = {
        'construction_neuve': 1200,
        'villa': 1500,
        'appartement': 1100,
        'renovation': 800,
        'extension': 1000,
        'commercial': 900,
        'industriel': 600,
        'gros_oeuvre': 500,
        'second_oeuvre': 400,
    }
    
    # Utiliser le type_projet comme chaîne de caractères
    type_projet_str = devis.type_projet if isinstance(devis.type_projet, str) else str(devis.type_projet)
    prix_m2 = prix_m2_base.get(type_projet_str, 1200)
    
    # Coefficient finition
    coef_finition = {
        'economique': 0.7,
        'standard': 1.0,
        'premium': 1.4,
        'luxe': 2.0,
    }.get(devis.niveau_finition, 1.0)
    
    cout_base = prix_m2 * surface * coef_finition
    
    return {
        'cout_min': Decimal(str(cout_base * 0.85)),
        'cout_max': Decimal(str(cout_base * 1.15)),
        'duree_jours': max(30, int(surface / 8)),
        'nb_ouvriers': max(2, math.ceil(surface / 40)),
    }


def get_constructeurs_proches(latitude, longitude, rayon_km=50, specialite=None):
    """
    Trouve les constructeurs dans un rayon donné.
    
    Args:
        latitude: Latitude du point de recherche
        longitude: Longitude du point de recherche
        rayon_km: Rayon de recherche en km
        specialite: Filtrer par spécialité (optionnel)
        
    Returns:
        Liste de tuples (ConstructeurProfile, distance_km)
    """
    from users.models import ConstructeurProfile
    
    queryset = ConstructeurProfile.objects.filter(
        est_visible=True,
        user__latitude__isnull=False,
        user__longitude__isnull=False,
    ).select_related('user')
    
    if specialite:
        queryset = queryset.filter(specialite_principale=specialite)
    
    resultats = []
    
    for profile in queryset:
        distance = calculer_distance(
            latitude,
            longitude,
            float(profile.user.latitude),
            float(profile.user.longitude)
        )
        
        # Vérifier que le constructeur intervient dans ce rayon
        if distance <= min(rayon_km, profile.rayon_intervention):
            resultats.append((profile, round(distance, 1)))
    
    # Trier par distance
    resultats.sort(key=lambda x: x[1])
    
    return resultats
