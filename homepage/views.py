from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.db.models import Avg, Count, Q
from django.views.decorators.http import require_GET, require_POST
from django.core.paginator import Paginator
from decimal import Decimal
import math

from users.models import User, ConstructeurProfile
from projects.models import Chantier
from reviews.models import Review
from .models import TypeProjet, ServiceDevis, DevisRequest, ReponseDevis
from .forms import SearchConstructeurForm, DevisRequestForm, DevisSimpleForm
from .utils import calculer_distance, geocoder_adresse, estimer_projet


def landing_page(request):
    """Page d'accueil publique avec recherche et statistiques"""
    
    # Statistiques globales
    stats = {
        'constructeurs': ConstructeurProfile.objects.filter(est_visible=True).count(),
        'projets_realises': Chantier.objects.filter(statut='termine').count(),
        'clients_satisfaits': User.objects.filter(role='client').count(),
    }
    
    # Constructeurs mis en avant (vérifiés avec meilleurs avis)
    constructeurs_featured = ConstructeurProfile.objects.filter(
        est_visible=True,
        est_verifie=True
    ).select_related('user').order_by('-projets_realises')[:6]
    
    # Types de projets disponibles
    types_projets = TypeProjet.objects.all()
    
    # Formulaire de recherche
    search_form = SearchConstructeurForm()
    
    context = {
        'stats': stats,
        'constructeurs_featured': constructeurs_featured,
        'types_projets': types_projets,
        'search_form': search_form,
    }
    
    return render(request, 'homepage/landing.html', context)


def search_constructeurs(request):
    """Recherche de constructeurs par localisation et critères"""
    
    form = SearchConstructeurForm(request.GET or None)
    constructeurs = []
    user_location = None
    
    if form.is_valid():
        ville = form.cleaned_data.get('ville')
        code_postal = form.cleaned_data.get('code_postal')
        rayon = form.cleaned_data.get('rayon', 50)
        specialite = form.cleaned_data.get('specialite')
        
        # Géocodage de l'adresse recherchée
        if ville or code_postal:
            adresse_recherche = f"{code_postal} {ville}".strip()
            user_location = geocoder_adresse(adresse_recherche)
        
        # Requête de base
        queryset = ConstructeurProfile.objects.filter(
            est_visible=True
        ).select_related('user')
        
        # Filtre par spécialité
        if specialite:
            queryset = queryset.filter(specialite_principale=specialite)
        
        # Calcul des distances si on a une localisation
        constructeurs_avec_distance = []
        for c in queryset:
            distance = None
            if user_location and c.user.has_location:
                distance = calculer_distance(
                    user_location['lat'],
                    user_location['lon'],
                    float(c.user.latitude),
                    float(c.user.longitude)
                )
                
                # Filtre par rayon
                if distance <= rayon:
                    constructeurs_avec_distance.append({
                        'profile': c,
                        'distance': round(distance, 1),
                        'note_moyenne': c.note_moyenne,
                        'nombre_avis': c.nombre_avis,
                    })
            else:
                # Si pas de coordonnées, inclure quand même
                constructeurs_avec_distance.append({
                    'profile': c,
                    'distance': None,
                    'note_moyenne': c.note_moyenne,
                    'nombre_avis': c.nombre_avis,
                })
        
        # Tri par distance (les plus proches en premier)
        constructeurs = sorted(
            constructeurs_avec_distance,
            key=lambda x: (x['distance'] is None, x['distance'] or 0)
        )
    else:
        # Sans recherche, afficher tous les constructeurs visibles
        queryset = ConstructeurProfile.objects.filter(
            est_visible=True
        ).select_related('user')[:20]
        
        constructeurs = [{
            'profile': c,
            'distance': None,
            'note_moyenne': c.note_moyenne,
            'nombre_avis': c.nombre_avis,
        } for c in queryset]
    
    # Pagination
    paginator = Paginator(constructeurs, 12)
    page = request.GET.get('page', 1)
    constructeurs_page = paginator.get_page(page)
    
    context = {
        'form': form,
        'constructeurs': constructeurs_page,
        'user_location': user_location,
        'total_results': len(constructeurs),
        'specialites': ConstructeurProfile.SPECIALITE_CHOICES,
    }
    
    return render(request, 'homepage/search_results.html', context)


def constructeur_profile_public(request, pk):
    """Page de profil public d'un constructeur"""
    
    profile = get_object_or_404(
        ConstructeurProfile.objects.select_related('user'),
        pk=pk,
        est_visible=True
    )
    
    # Projets terminés (portfolio)
    projets_termines = Chantier.objects.filter(
        constructeur=profile.user,
        statut='termine'
    ).order_by('-date_fin_reelle')[:6]
    
    # Avis clients
    avis = Review.objects.filter(
        constructor=profile.user
    ).select_related('client').order_by('-created_at')[:10]
    
    # Statistiques
    stats = {
        'projets_total': Chantier.objects.filter(constructeur=profile.user).count(),
        'projets_termines': projets_termines.count(),
        'note_moyenne': profile.note_moyenne,
        'nombre_avis': profile.nombre_avis,
    }
    
    context = {
        'profile': profile,
        'projets': projets_termines,
        'avis': avis,
        'stats': stats,
    }
    
    return render(request, 'homepage/constructeur_profile.html', context)


def devis_form(request):
    """Formulaire de demande de devis avec estimation AI"""
    
    if request.method == 'POST':
        form = DevisRequestForm(request.POST)
        if form.is_valid():
            devis = form.save(commit=False)
            
            # Récupérer le gouvernorat depuis le formulaire
            gouvernorat = request.POST.get('gouvernorat', '')
            if gouvernorat:
                devis.gouvernorat = gouvernorat
            
            # Géocodage de l'adresse du projet (adapté pour la Tunisie)
            adresse_complete = f"{devis.adresse}, {devis.ville}, {gouvernorat}, Tunisie"
            location = geocoder_adresse(adresse_complete)
            if location:
                devis.latitude = Decimal(str(location['lat']))
                devis.longitude = Decimal(str(location['lon']))
            
            # Enregistrer l'IP
            devis.ip_address = request.META.get('REMOTE_ADDR')
            
            # Lier à l'utilisateur si connecté
            if request.user.is_authenticated:
                devis.utilisateur = request.user
            
            devis.save()
            form.save_m2m()  # Sauvegarder les relations M2M
            
            # Calculer l'estimation AI
            estimation = estimer_projet(devis)
            devis.estimation_cout_min = estimation['cout_min']
            devis.estimation_cout_max = estimation['cout_max']
            devis.estimation_duree = estimation['duree_jours']
            devis.estimation_ouvriers = estimation['nb_ouvriers']
            devis.save()
            
            return redirect('homepage:devis_result', pk=devis.pk)
    else:
        form = DevisRequestForm()
        
        # Pré-remplir si utilisateur connecté
        if request.user.is_authenticated:
            form.initial.update({
                'nom': request.user.last_name,
                'prenom': request.user.first_name,
                'email': request.user.email,
                'telephone': request.user.phone,
            })
    
    types_projets = TypeProjet.objects.all()
    services = ServiceDevis.objects.filter(est_actif=True)
    
    context = {
        'form': form,
        'types_projets': types_projets,
        'services': services,
    }
    
    return render(request, 'homepage/devis_form.html', context)


def devis_result(request, pk):
    """Affichage du résultat de l'estimation avec constructeurs recommandés"""
    
    devis = get_object_or_404(DevisRequest, pk=pk)
    
    # Trouver les constructeurs à proximité
    constructeurs_proches = []
    
    if devis.latitude and devis.longitude:
        for profile in ConstructeurProfile.objects.filter(est_visible=True).select_related('user'):
            if profile.user.has_location:
                distance = calculer_distance(
                    float(devis.latitude),
                    float(devis.longitude),
                    float(profile.user.latitude),
                    float(profile.user.longitude)
                )
                
                if distance <= profile.rayon_intervention:
                    constructeurs_proches.append({
                        'profile': profile,
                        'distance': round(distance, 1),
                        'note_moyenne': profile.note_moyenne,
                        'nombre_avis': profile.nombre_avis,
                    })
        
        # Trier par distance
        constructeurs_proches.sort(key=lambda x: x['distance'])
    
    context = {
        'devis': devis,
        'constructeurs': constructeurs_proches[:10],
    }
    
    return render(request, 'homepage/devis_result.html', context)


@require_GET
def api_estimation(request):
    """API pour estimation en temps réel (AJAX)"""
    
    try:
        surface = int(request.GET.get('surface', 0))
        type_projet_id = request.GET.get('type_projet')
        niveau_finition = request.GET.get('niveau_finition', 'standard')
        services_ids = request.GET.getlist('services')
        
        if surface <= 0:
            return JsonResponse({'error': 'Surface invalide'}, status=400)
        
        # Récupérer le type de projet
        type_projet = None
        if type_projet_id:
            try:
                type_projet = TypeProjet.objects.get(pk=type_projet_id)
            except TypeProjet.DoesNotExist:
                pass
        
        # Récupérer les services
        services = ServiceDevis.objects.filter(pk__in=services_ids) if services_ids else []
        
        # Calculer l'estimation
        estimation = estimer_projet_simple(
            surface=surface,
            type_projet=type_projet,
            niveau_finition=niveau_finition,
            services=services
        )
        
        return JsonResponse(estimation)
        
    except (ValueError, TypeError) as e:
        return JsonResponse({'error': str(e)}, status=400)


def estimer_projet_simple(surface, type_projet=None, niveau_finition='standard', services=None):
    """
    Estimation simplifiée pour l'API AJAX.
    Version basique qui sera améliorée avec le modèle ML.
    """
    
    # Coefficients par niveau de finition
    COEF_FINITION = {
        'economique': 0.7,
        'standard': 1.0,
        'premium': 1.4,
        'luxe': 2.0,
    }
    
    # Prix de base au m²
    prix_base_m2 = float(type_projet.coefficient_prix_m2) if type_projet else 1500
    
    # Appliquer coefficient finition
    coef = COEF_FINITION.get(niveau_finition, 1.0)
    prix_m2 = prix_base_m2 * coef
    
    # Ajouter coût des services
    cout_services = 0
    if services:
        for service in services:
            cout_services += float(service.prix_m2_base) * surface
    
    # Calcul final
    cout_base = prix_m2 * surface
    cout_total = cout_base + cout_services
    
    # Fourchette (±15%)
    cout_min = cout_total * 0.85
    cout_max = cout_total * 1.15
    
    # Durée estimée (base: 1 jour pour 10m²)
    duree_base = max(30, surface / 10)
    if type_projet:
        duree_base *= float(type_projet.coefficient_duree)
    
    # Nombre d'ouvriers (1 pour 50m²)
    nb_ouvriers = max(2, math.ceil(surface / 50))
    
    return {
        'cout_min': round(cout_min, 2),
        'cout_max': round(cout_max, 2),
        'cout_moyen': round(cout_total, 2),
        'duree_jours': int(duree_base),
        'duree_mois': round(duree_base / 30, 1),
        'nb_ouvriers': nb_ouvriers,
    }


def devis_simple(request):
    """
    Formulaire de devis simplifié - uniquement les champs du dataset ML.
    Estimation instantanée via AJAX.
    """
    form = DevisSimpleForm()
    return render(request, 'homepage/devis_simple.html', {'form': form})


@require_GET
def api_estimation_simple(request):
    """
    API d'estimation basée sur le modèle ML tunisien.
    Retourne: coût, durée, nombre d'ouvriers.
    """
    try:
        # Récupérer les paramètres
        gouvernorat = request.GET.get('gouvernorat', '')
        type_projet = request.GET.get('type_projet', 'construction_neuve')
        surface = int(request.GET.get('surface', 0))
        nombre_pieces = int(request.GET.get('nombre_pieces', 4))
        nombre_etages = int(request.GET.get('nombre_etages', 1))
        niveau_finition = request.GET.get('niveau_finition', 'standard')
        mois_debut = request.GET.get('mois_debut')
        
        if surface <= 0:
            return JsonResponse({'error': 'Surface invalide'}, status=400)
        
        if not gouvernorat:
            return JsonResponse({'error': 'Gouvernorat requis'}, status=400)
        
        if not type_projet:
            return JsonResponse({'error': 'Type de projet requis'}, status=400)
        
        # Utiliser le modèle ML via l'estimateur
        from ai_module.estimator import estimer_projet_construction
        
        result = estimer_projet_construction(
            surface=surface,
            type_projet=type_projet,
            niveau_finition=niveau_finition,
            code_postal=gouvernorat,  # L'estimateur utilise gouvernorat comme code_postal
            nombre_etages=nombre_etages,
        )
        
        return JsonResponse({
            'cout_min': float(result['cout_min']),
            'cout_max': float(result['cout_max']),
            'cout_moyen': float(result['cout_moyen']),
            'duree_jours': result['duree_jours'],
            'duree_mois': result['duree_mois'],
            'nb_ouvriers': result['nb_ouvriers'],
            'confiance': result['confiance'],
            'source': result['details'].get('source', 'rules_based'),
            'gouvernorat': gouvernorat,
            'type_projet': type_projet,
        })
        
    except (ValueError, TypeError) as e:
        return JsonResponse({'error': f'Erreur de paramètre: {str(e)}'}, status=400)
    except Exception as e:
        return JsonResponse({'error': f'Erreur serveur: {str(e)}'}, status=500)
