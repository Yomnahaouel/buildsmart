"""
Vues API pour le module AI.
Fournit des endpoints pour l'estimation de coûts et les recommandations.
"""

from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.csrf import csrf_exempt
from django.contrib.admin.views.decorators import staff_member_required
import json

from .estimator import ProjectEstimator
from .ml_predictor import get_cost_predictor, ConstructorRecommender


@require_GET
def api_estimate(request):
    """
    API endpoint pour obtenir une estimation de projet.
    
    GET /ai/api/estimate/?surface=150&type_projet=construction_neuve&niveau_finition=standard
    
    Params:
        - surface (required): Surface en m²
        - type_projet: Type de projet
        - niveau_finition: Niveau de finition
        - code_postal: Code postal pour le coefficient régional
        - nombre_etages: Nombre d'étages
        
    Returns:
        JSON avec l'estimation de coût et durée
    """
    try:
        # Récupérer les paramètres
        surface = int(request.GET.get('surface', 0))
        
        if surface <= 0:
            return JsonResponse({
                'error': 'Surface invalide ou manquante',
                'code': 'INVALID_SURFACE'
            }, status=400)
        
        type_projet = request.GET.get('type_projet', 'construction_neuve')
        niveau_finition = request.GET.get('niveau_finition', 'standard')
        code_postal = request.GET.get('code_postal', '')
        nombre_etages = int(request.GET.get('nombre_etages', 1))
        nombre_pieces = int(request.GET.get('nombre_pieces', 4))
        
        # Utiliser le prédicteur ML (avec fallback vers règles)
        predictor = get_cost_predictor()
        result = predictor.predict(
            surface=surface,
            type_projet=type_projet,
            niveau_finition=niveau_finition,
            code_postal=code_postal,
            nombre_etages=nombre_etages,
            nombre_pieces=nombre_pieces,
        )
        
        return JsonResponse({
            'success': True,
            'estimation': result.to_dict(),
            'formatted': {
                'cout_min': f"{result.cout_min:,.0f} TND",
                'cout_max': f"{result.cout_max:,.0f} TND",
                'cout_moyen': f"{result.cout_predit:,.0f} TND",
                'duree': f"{result.duree_jours} jours ({result.duree_jours / 30:.1f} mois)",
                'ouvriers': f"{result.nb_ouvriers} ouvriers",
            },
            'devise': 'TND'
        })
        
    except ValueError as e:
        return JsonResponse({
            'error': f'Valeur invalide: {str(e)}',
            'code': 'INVALID_VALUE'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'error': f'Erreur serveur: {str(e)}',
            'code': 'SERVER_ERROR'
        }, status=500)


@require_GET
def api_recommend_constructors(request):
    """
    API endpoint pour recommander des constructeurs.
    
    GET /ai/api/recommend/?lat=48.8566&lon=2.3522&type_projet=renovation
    
    Params:
        - lat (required): Latitude du projet
        - lon (required): Longitude du projet
        - type_projet: Type de projet
        - budget: Budget du client
        - limit: Nombre max de résultats
        
    Returns:
        JSON avec les constructeurs recommandés et leurs scores
    """
    try:
        lat = float(request.GET.get('lat', 0))
        lon = float(request.GET.get('lon', 0))
        
        if lat == 0 or lon == 0:
            return JsonResponse({
                'error': 'Coordonnées GPS requises (lat, lon)',
                'code': 'MISSING_COORDINATES'
            }, status=400)
        
        type_projet = request.GET.get('type_projet', 'construction_neuve')
        budget = request.GET.get('budget')
        limit = int(request.GET.get('limit', 10))
        
        budget_float = float(budget) if budget else None
        
        recommender = ConstructorRecommender()
        results = recommender.recommend(
            latitude=lat,
            longitude=lon,
            type_projet=type_projet,
            budget=budget_float,
            limit=limit,
        )
        
        # Formater les résultats
        recommendations = []
        for r in results:
            profile = r['profile']
            recommendations.append({
                'id': profile.id,
                'nom_entreprise': profile.nom_entreprise,
                'specialite': profile.get_specialite_principale_display(),
                'distance_km': r['distance'],
                'score': r['score'],
                'note_moyenne': profile.note_moyenne,
                'nb_avis': profile.nombre_avis,
                'est_verifie': profile.est_verifie,
                'scores_detail': r['scores_detail'],
            })
        
        return JsonResponse({
            'success': True,
            'count': len(recommendations),
            'recommendations': recommendations,
        })
        
    except ValueError as e:
        return JsonResponse({
            'error': f'Valeur invalide: {str(e)}',
            'code': 'INVALID_VALUE'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'error': f'Erreur serveur: {str(e)}',
            'code': 'SERVER_ERROR'
        }, status=500)


@require_GET
def api_model_status(request):
    """
    API endpoint pour vérifier le statut du modèle ML.
    
    GET /ai/api/status/
    
    Returns:
        JSON avec les infos sur le modèle
    """
    predictor = get_cost_predictor()
    
    return JsonResponse({
        'model_loaded': predictor.is_trained(),
        'metadata': predictor.metadata,
        'source': 'ml_model' if predictor.is_trained() else 'rules_based',
    })


@staff_member_required
def dashboard_ai(request):
    """
    Dashboard admin pour le module AI.
    Affiche les statistiques et permet de gérer les modèles.
    """
    from .data_collector import DataCollector
    
    context = {
        'predictor': get_cost_predictor(),
    }
    
    # Collecter des stats si possible
    try:
        df_chantiers = DataCollector.get_chantiers_dataset()
        context['stats_chantiers'] = {
            'total': len(df_chantiers),
            'cout_moyen': df_chantiers['cout_reel'].mean() if not df_chantiers.empty else 0,
            'duree_moyenne': df_chantiers['duree_reelle'].mean() if not df_chantiers.empty else 0,
        }
    except Exception as e:
        context['stats_error'] = str(e)
    
    return render(request, 'ai_module/dashboard.html', context)


@csrf_exempt
@require_POST
@staff_member_required
def api_train_model(request):
    """
    API endpoint pour déclencher l'entraînement du modèle.
    Réservé aux admins.
    
    POST /ai/api/train/
    """
    try:
        from .data_collector import DataCollector
        
        df = DataCollector.get_chantiers_dataset()
        
        if df.empty or len(df) < 10:
            return JsonResponse({
                'error': f'Pas assez de données ({len(df)} échantillons)',
                'code': 'INSUFFICIENT_DATA'
            }, status=400)
        
        predictor = get_cost_predictor()
        metrics = predictor.train(df, target_col='cout_reel')
        
        if metrics:
            return JsonResponse({
                'success': True,
                'message': 'Modèle entraîné avec succès',
                'metrics': metrics,
            })
        else:
            return JsonResponse({
                'error': 'Échec de l\'entraînement',
                'code': 'TRAINING_FAILED'
            }, status=500)
            
    except Exception as e:
        return JsonResponse({
            'error': str(e),
            'code': 'SERVER_ERROR'
        }, status=500)
