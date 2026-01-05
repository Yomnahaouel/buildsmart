"""
Module d'estimation AI pour BuildSmart.

Ce module fournit des estimations de coût et durée pour les projets de construction.
Il utilise actuellement un modèle basé sur des règles métier, mais est conçu pour
être facilement remplacé par un modèle ML entraîné sur les données réelles.

Structure pour le futur modèle ML:
1. Collecte de données: Les chantiers terminés avec coûts réels
2. Features: surface, type_projet, région, niveau_finition, services
3. Target: cout_reel, duree_reelle
4. Modèle: Régression (Random Forest, XGBoost, ou Neural Network)
"""

import math
from decimal import Decimal
from dataclasses import dataclass
from typing import Optional, List, Dict, Any
import json
import os

# Chemin vers les modèles ML sauvegardés
ML_MODELS_DIR = os.path.join(os.path.dirname(__file__), 'ml_models')


@dataclass
class EstimationResult:
    """Résultat d'une estimation de projet"""
    cout_min: Decimal
    cout_max: Decimal
    cout_moyen: Decimal
    duree_jours: int
    duree_mois: float
    nb_ouvriers: int
    confiance: float  # Score de confiance 0-1
    facteurs_risque: List[str]
    details: Dict[str, Any]


class CoefficientManager:
    """
    Gère les coefficients utilisés pour l'estimation.
    Ces coefficients peuvent être ajustés via l'admin ou appris par ML.
    """
    
    # Prix de base au m² selon le type de projet (en TND - Dinar Tunisien)
    # Basé sur les prix du marché tunisien 2024-2025
    PRIX_M2_BASE = {
        'construction_neuve': 1200,    # 1200-1800 TND/m² selon finition
        'renovation': 800,              # 600-1000 TND/m²
        'extension': 1000,              # 800-1200 TND/m²
        'gros_oeuvre': 500,             # 400-600 TND/m²
        'second_oeuvre': 400,           # 300-500 TND/m²
        'tous_corps': 1000,             # Travaux complets
        'villa': 1500,                  # Villa haut standing
        'appartement': 1100,            # Appartement standard
        'commercial': 900,              # Local commercial
        'industriel': 600,              # Bâtiment industriel
        'default': 1000,
    }
    
    # Devise utilisée
    DEVISE = 'TND'
    
    # Coefficient selon le niveau de finition
    COEF_FINITION = {
        'economique': 0.7,
        'standard': 1.0,
        'premium': 1.4,
        'luxe': 2.0,
    }
    
    # Coefficient régional basé sur le coût de la vie en Tunisie
    COEF_REGIONAL = {
        # Grand Tunis (zone la plus chère)
        'tunis': 1.35,
        'ariana': 1.30,
        'ben_arous': 1.25,
        'manouba': 1.20,
        
        # Zones côtières touristiques
        'sousse': 1.20,
        'monastir': 1.15,
        'nabeul': 1.15,
        'hammamet': 1.20,
        'sfax': 1.15,
        'mahdia': 1.10,
        'bizerte': 1.10,
        'gabes': 1.05,
        
        # Zones intérieures
        'kairouan': 1.00,
        'kasserine': 0.95,
        'sidi_bouzid': 0.95,
        'gafsa': 1.00,
        'beja': 0.95,
        'jendouba': 0.95,
        'kef': 0.95,
        'siliana': 0.95,
        'zaghouan': 1.00,
        
        # Sud tunisien
        'medenine': 1.00,
        'tataouine': 0.95,
        'tozeur': 1.00,
        'kebili': 0.95,
        'djerba': 1.15,
        
        # Par défaut
        'default': 1.0,
    }
    
    # Coefficient saisonnier (variation des prix selon la saison)
    COEF_SAISONNIER = {
        1: 0.95,   # Janvier - basse saison
        2: 0.95,   # Février
        3: 1.0,    # Mars - reprise
        4: 1.05,   # Avril
        5: 1.1,    # Mai - haute saison
        6: 1.1,    # Juin
        7: 1.05,   # Juillet
        8: 0.95,   # Août - vacances
        9: 1.1,    # Septembre - haute saison
        10: 1.05,  # Octobre
        11: 1.0,   # Novembre
        12: 0.95,  # Décembre
    }
    
    @classmethod
    def get_prix_m2(cls, type_projet: str) -> float:
        return cls.PRIX_M2_BASE.get(type_projet, cls.PRIX_M2_BASE['default'])
    
    @classmethod
    def get_coef_finition(cls, niveau: str) -> float:
        return cls.COEF_FINITION.get(niveau, 1.0)
    
    @classmethod
    def get_coef_regional(cls, gouvernorat: str) -> float:
        """Retourne le coefficient régional pour un gouvernorat tunisien.
        
        Args:
            gouvernorat: Nom du gouvernorat (tunis, sfax, sousse, etc.)
                        ou code postal tunisien
        """
        if not gouvernorat:
            return cls.COEF_REGIONAL['default']
        
        # Normaliser le nom (minuscule, sans accents, underscores)
        gouvernorat_clean = gouvernorat.lower().strip()
        gouvernorat_clean = gouvernorat_clean.replace(' ', '_').replace('-', '_')
        
        # Chercher directement
        if gouvernorat_clean in cls.COEF_REGIONAL:
            return cls.COEF_REGIONAL[gouvernorat_clean]
        
        # Si c'est un code postal tunisien (4 chiffres)
        if gouvernorat_clean.isdigit() and len(gouvernorat_clean) == 4:
            code_mapping = {
                '1': 'tunis', '2': 'ariana', '20': 'ben_arous', '21': 'manouba',
                '40': 'sousse', '50': 'monastir', '80': 'nabeul', '30': 'sfax',
                '51': 'mahdia', '70': 'bizerte', '60': 'gabes', '31': 'kairouan',
                '12': 'kasserine', '94': 'sidi_bouzid', '21': 'gafsa',
                '90': 'beja', '81': 'jendouba', '71': 'kef', '61': 'siliana',
                '11': 'zaghouan', '41': 'medenine', '32': 'tataouine',
                '22': 'tozeur', '42': 'kebili'
            }
            prefix = gouvernorat_clean[:2]
            if prefix in code_mapping:
                return cls.COEF_REGIONAL.get(code_mapping[prefix], cls.COEF_REGIONAL['default'])
            prefix = gouvernorat_clean[:1]
            if prefix in code_mapping:
                return cls.COEF_REGIONAL.get(code_mapping[prefix], cls.COEF_REGIONAL['default'])
        
        return cls.COEF_REGIONAL['default']


class ProjectEstimator:
    """
    Estimateur de projet de construction.
    
    Utilise un modèle basé sur des règles métier.
    Préparé pour intégration avec un modèle ML.
    """
    
    def __init__(self):
        self.coefficients = CoefficientManager()
        self.ml_predictor = None
        self._load_ml_model()
    
    def _load_ml_model(self):
        """Charge le modèle ML si disponible"""
        try:
            from .ml_predictor import CostPredictor
            self.ml_predictor = CostPredictor()
            if self.ml_predictor.model is not None:
                print("✅ Modèle ML chargé avec succès")
            else:
                print("⚠️ Modèle ML non disponible, utilisation des règles métier")
                self.ml_predictor = None
        except Exception as e:
            print(f"❌ Erreur chargement modèle ML: {e}")
            self.ml_predictor = None
    
    def estimate(
        self,
        surface: int,
        type_projet: Optional[str] = None,
        niveau_finition: str = 'standard',
        code_postal: Optional[str] = None,
        nombre_etages: int = 1,
        services: Optional[List] = None,
        type_projet_obj=None,
    ) -> EstimationResult:
        """
        Estime le coût et la durée d'un projet.
        Utilise le modèle ML si disponible, sinon les règles métier.
        
        Args:
            surface: Surface en m²
            type_projet: Type de projet (construction_neuve, renovation, etc.)
            niveau_finition: Niveau de finition (economique, standard, premium, luxe)
            code_postal: Code postal ou gouvernorat pour coefficient régional
            nombre_etages: Nombre d'étages
            services: Liste des services demandés
            type_projet_obj: Objet TypeProjet (ignoré si type_projet est fourni)
            
        Returns:
            EstimationResult avec les détails de l'estimation
        """
        # Déterminer le type de projet final
        type_projet_final = type_projet or 'construction_neuve'
        
        # === UTILISER LE MODÈLE ML SI DISPONIBLE ===
        if self.ml_predictor is not None and self.ml_predictor.model is not None:
            try:
                ml_result = self.ml_predictor.predict(
                    surface=surface,
                    type_projet=type_projet_final,
                    niveau_finition=niveau_finition,
                    code_postal=code_postal or '',
                    nombre_etages=nombre_etages,
                    nombre_pieces=max(1, int(surface / 20)),  # Estimation
                )
                
                # Ajouter le coût des services si présents
                cout_services = Decimal('0')
                if services:
                    for service in services:
                        cout_services += Decimal(str(service.prix_m2_base)) * surface
                
                cout_predit = Decimal(str(ml_result.cout_predit)) + cout_services
                cout_min = Decimal(str(ml_result.cout_min)) + cout_services
                cout_max = Decimal(str(ml_result.cout_max)) + cout_services
                
                return EstimationResult(
                    cout_min=cout_min,
                    cout_max=cout_max,
                    cout_moyen=cout_predit,
                    duree_jours=ml_result.duree_jours,
                    duree_mois=round(ml_result.duree_jours / 30, 1),
                    nb_ouvriers=ml_result.nb_ouvriers,
                    confiance=ml_result.confiance,
                    facteurs_risque=[],
                    details={
                        'source': 'ml_model',
                        'version': ml_result.model_version,
                        'type_projet': type_projet_final,
                        'gouvernorat': code_postal,
                        'cout_services': float(cout_services),
                    }
                )
            except Exception as e:
                print(f"⚠️ Erreur ML, fallback vers règles: {e}")
        
        # === FALLBACK: CALCUL PAR RÈGLES MÉTIER ===
        prix_m2 = self.coefficients.get_prix_m2(type_projet_final)
        
        # Appliquer les coefficients
        coef_finition = self.coefficients.get_coef_finition(niveau_finition)
        coef_regional = self.coefficients.get_coef_regional(code_postal)
        coef_etages = 1 + (nombre_etages - 1) * 0.05  # +5% par étage supplémentaire
        
        prix_m2_ajuste = prix_m2 * coef_finition * coef_regional * coef_etages
        
        # Coût de base
        cout_base = prix_m2_ajuste * surface
        
        # Coût des services
        cout_services = 0
        if services:
            for service in services:
                cout_services += float(service.prix_m2_base) * surface
        
        cout_total = cout_base + cout_services
        
        # Marge d'erreur basée sur la confiance
        # Plus le projet est grand, plus l'estimation est fiable
        confiance = min(0.9, 0.6 + (surface / 1000) * 0.1)
        marge = 0.2 - (confiance * 0.1)  # 10-20% de marge
        
        cout_min = Decimal(str(cout_total * (1 - marge)))
        cout_max = Decimal(str(cout_total * (1 + marge)))
        cout_moyen = Decimal(str(cout_total))
        
        # === CALCUL DE LA DURÉE ===
        
        # Base: 1 jour pour 8m² (construction neuve)
        duree_base = surface / 8
        
        # Ajuster selon le type de projet
        if type_projet_obj:
            duree_base *= float(type_projet_obj.coefficient_duree)
        elif type_projet:
            coef_duree_type = {
                'construction_neuve': 1.0,
                'renovation': 0.7,
                'extension': 0.6,
                'gros_oeuvre': 0.5,
                'second_oeuvre': 0.4,
            }
            duree_base *= coef_duree_type.get(type_projet, 1.0)
        
        # Ajuster selon le niveau de finition
        coef_duree_finition = {
            'economique': 0.8,
            'standard': 1.0,
            'premium': 1.2,
            'luxe': 1.5,
        }
        duree_base *= coef_duree_finition.get(niveau_finition, 1.0)
        
        # Minimum 30 jours, arrondi
        duree_jours = max(30, int(round(duree_base)))
        duree_mois = round(duree_jours / 30, 1)
        
        # === CALCUL OUVRIERS ===
        
        # Base: 1 ouvrier pour 40m², min 2, max 25
        nb_ouvriers = max(2, min(25, math.ceil(surface / 40)))
        
        # === FACTEURS DE RISQUE ===
        
        facteurs_risque = []
        
        if surface > 500:
            facteurs_risque.append("Grand projet: risque de dépassement de délai")
        
        if niveau_finition == 'luxe':
            facteurs_risque.append("Finitions luxe: délais d'approvisionnement possibles")
        
        if nombre_etages > 3:
            facteurs_risque.append("Construction en hauteur: complexité accrue")
        
        # === DÉTAILS ===
        
        details = {
            'prix_m2_base': prix_m2,
            'prix_m2_ajuste': round(prix_m2_ajuste, 2),
            'coef_finition': coef_finition,
            'coef_regional': coef_regional,
            'coef_etages': coef_etages,
            'cout_base': round(cout_base, 2),
            'cout_services': round(cout_services, 2),
        }
        
        return EstimationResult(
            cout_min=cout_min.quantize(Decimal('0.01')),
            cout_max=cout_max.quantize(Decimal('0.01')),
            cout_moyen=cout_moyen.quantize(Decimal('0.01')),
            duree_jours=duree_jours,
            duree_mois=duree_mois,
            nb_ouvriers=nb_ouvriers,
            confiance=confiance,
            facteurs_risque=facteurs_risque,
            details=details,
        )


# Instance globale de l'estimateur
estimator = ProjectEstimator()


def estimer_projet_construction(
    surface: int,
    type_projet: str = None,
    niveau_finition: str = 'standard',
    code_postal: str = None,
    nombre_etages: int = 1,
    services=None,
    type_projet_obj=None,
) -> Dict[str, Any]:
    """
    Fonction principale d'estimation pour l'intégration avec les vues.
    
    Returns:
        Dictionnaire avec les résultats de l'estimation
    """
    result = estimator.estimate(
        surface=surface,
        type_projet=type_projet,
        niveau_finition=niveau_finition,
        code_postal=code_postal,
        nombre_etages=nombre_etages,
        services=services,
        type_projet_obj=type_projet_obj,
    )
    
    return {
        'cout_min': result.cout_min,
        'cout_max': result.cout_max,
        'cout_moyen': result.cout_moyen,
        'duree_jours': result.duree_jours,
        'duree_mois': result.duree_mois,
        'nb_ouvriers': result.nb_ouvriers,
        'confiance': result.confiance,
        'facteurs_risque': result.facteurs_risque,
        'details': result.details,
    }
