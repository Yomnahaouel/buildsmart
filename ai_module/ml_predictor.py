"""
Modèle ML pour la prédiction des coûts et durées de construction.
Utilise les données historiques des chantiers terminés.

Ce module gère:
1. L'entraînement du modèle sur les données historiques
2. La prédiction pour les nouveaux projets
3. La sauvegarde/chargement des modèles entraînés
4. L'évaluation et le monitoring des performances
"""

import os
import json
import pickle
import numpy as np
import pandas as pd
from datetime import datetime
from typing import Dict, Any, Optional, Tuple
from dataclasses import dataclass, asdict

# Chemin vers les modèles sauvegardés
MODELS_DIR = os.path.join(os.path.dirname(__file__), 'ml_models')


@dataclass
class PredictionResult:
    """Résultat d'une prédiction ML"""
    cout_predit: float
    cout_min: float
    cout_max: float
    duree_jours: int
    nb_ouvriers: int
    confiance: float
    source: str  # 'ml_model' ou 'rules_based'
    model_version: str
    
    def to_dict(self) -> dict:
        return asdict(self)


class FeatureEngineering:
    """
    Classe pour la préparation des features.
    Gère l'encoding, la normalisation et la création de features.
    """
    
    # Mappings pour l'encoding
    NIVEAU_FINITION_MAP = {
        'economique': 0,
        'standard': 1,
        'premium': 2,
        'luxe': 3,
    }
    
    TYPE_PROJET_MAP = {
        'construction_neuve': 0,
        'renovation': 1,
        'extension': 2,
        'gros_oeuvre': 3,
        'second_oeuvre': 4,
        'villa': 5,
        'appartement': 6,
        'commercial': 7,
        'industriel': 8,
        'tous_corps': 9,
    }
    
    SAISON_MAP = {
        'printemps': 0,
        'ete': 1,
        'automne': 2,
        'hiver': 3,
    }
    
    # Coefficients régionaux tunisiens (basés sur le coût de la vie)
    COEF_GOUVERNORAT = {
        # Grand Tunis
        'tunis': 1.35,
        'ariana': 1.30,
        'ben_arous': 1.25,
        'manouba': 1.20,
        # Côtes touristiques
        'sousse': 1.20,
        'monastir': 1.15,
        'nabeul': 1.15,
        'sfax': 1.15,
        'mahdia': 1.10,
        'bizerte': 1.10,
        'gabes': 1.05,
        # Intérieur
        'kairouan': 1.00,
        'kasserine': 0.95,
        'sidi_bouzid': 0.95,
        'gafsa': 1.00,
        'beja': 0.95,
        'jendouba': 0.95,
        'kef': 0.95,
        'siliana': 0.95,
        'zaghouan': 1.00,
        # Sud
        'medenine': 1.00,
        'tataouine': 0.95,
        'tozeur': 1.00,
        'kebili': 0.95,
        'djerba': 1.15,
    }
    
    # Mapping codes postaux tunisiens vers gouvernorats
    CODE_POSTAL_MAPPING = {
        '1': 'tunis', '2': 'ariana', '20': 'ben_arous', '21': 'manouba',
        '40': 'sousse', '50': 'monastir', '80': 'nabeul', '30': 'sfax',
        '51': 'mahdia', '70': 'bizerte', '60': 'gabes', '31': 'kairouan',
        '12': 'kasserine', '94': 'sidi_bouzid', '22': 'gafsa',
        '90': 'beja', '81': 'jendouba', '71': 'kef', '61': 'siliana',
        '11': 'zaghouan', '41': 'medenine', '32': 'tataouine',
        '23': 'tozeur', '42': 'kebili'
    }
    
    @classmethod
    def prepare_features(cls, data: Dict[str, Any]) -> np.ndarray:
        """
        Prépare les features pour le modèle ML.
        
        Args:
            data: Dictionnaire avec les données brutes
            
        Returns:
            np.ndarray avec les features préparées
        """
        features = []
        
        # Surface (normalisée log)
        surface = data.get('surface', 100)
        features.append(np.log1p(surface))
        
        # Type de projet (one-hot ou ordinal)
        type_projet = data.get('type_projet', 'construction_neuve')
        features.append(cls.TYPE_PROJET_MAP.get(type_projet, 5))
        
        # Niveau de finition
        niveau = data.get('niveau_finition', 'standard')
        features.append(cls.NIVEAU_FINITION_MAP.get(niveau, 1))
        
        # Coefficient régional tunisien
        gouvernorat = data.get('gouvernorat', data.get('code_postal', ''))
        coef = cls._get_coef_regional(gouvernorat)
        features.append(coef)
        
        # Nombre d'étages
        features.append(data.get('nombre_etages', data.get('nb_etages', 1)))
        
        # Nombre de pièces
        features.append(data.get('nombre_pieces', data.get('nb_pieces', 4)))
        
        # Mois de début (pour saisonnalité)
        mois = data.get('mois_debut', data.get('mois_debut', datetime.now().month))
        # Encoder cycliquement
        features.append(np.sin(2 * np.pi * mois / 12))
        features.append(np.cos(2 * np.pi * mois / 12))
        
        return np.array(features).reshape(1, -1)
    
    @classmethod
    def _get_coef_regional(cls, gouvernorat: str) -> float:
        """Retourne le coefficient régional pour un gouvernorat tunisien."""
        if not gouvernorat:
            return 1.0
        
        gouvernorat_clean = str(gouvernorat).lower().strip().replace(' ', '_').replace('-', '_')
        
        # Chercher directement par nom
        if gouvernorat_clean in cls.COEF_GOUVERNORAT:
            return cls.COEF_GOUVERNORAT[gouvernorat_clean]
        
        # Si c'est un code postal tunisien (4 chiffres)
        if gouvernorat_clean.isdigit():
            for prefix_len in [2, 1]:
                prefix = gouvernorat_clean[:prefix_len]
                if prefix in cls.CODE_POSTAL_MAPPING:
                    gov = cls.CODE_POSTAL_MAPPING[prefix]
                    return cls.COEF_GOUVERNORAT.get(gov, 1.0)
        
        return 1.0
    
    @classmethod
    def get_feature_names(cls) -> list:
        """Retourne les noms des features"""
        return [
            'log_surface',
            'type_projet',
            'niveau_finition',
            'coef_regional',
            'nb_etages',
            'nb_pieces',
            'mois_sin',
            'mois_cos',
        ]


class CostPredictor:
    """
    Prédicteur de coûts basé sur Machine Learning.
    Utilise un modèle de régression entraîné sur les données historiques.
    """
    
    MODEL_FILE = 'cost_model.pkl'
    METADATA_FILE = 'cost_model_metadata.json'
    
    def __init__(self):
        self.model = None
        self.metadata = {}
        self.feature_engineering = FeatureEngineering()
        self._load_model()
    
    def _load_model(self):
        """Charge le modèle sauvegardé s'il existe"""
        model_path = os.path.join(MODELS_DIR, self.MODEL_FILE)
        metadata_path = os.path.join(MODELS_DIR, self.METADATA_FILE)
        
        if os.path.exists(model_path):
            try:
                with open(model_path, 'rb') as f:
                    self.model = pickle.load(f)
                
                if os.path.exists(metadata_path):
                    with open(metadata_path, 'r') as f:
                        self.metadata = json.load(f)
                
                print(f"✅ Modèle ML chargé (version: {self.metadata.get('version', 'inconnue')})")
            except Exception as e:
                print(f"⚠️ Erreur chargement modèle: {e}")
                self.model = None
    
    def is_trained(self) -> bool:
        """Vérifie si un modèle est disponible"""
        return self.model is not None
    
    def train(self, data: pd.DataFrame, target_col: str = 'cout_reel') -> Dict[str, float]:
        """
        Entraîne le modèle sur les données historiques.
        
        Args:
            data: DataFrame avec les features et targets
            target_col: Nom de la colonne cible
            
        Returns:
            Dict avec les métriques d'évaluation
        """
        try:
            from sklearn.ensemble import GradientBoostingRegressor
            from sklearn.model_selection import train_test_split, cross_val_score
            from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
        except ImportError:
            print("⚠️ scikit-learn non installé. Installation requise: pip install scikit-learn")
            return {}
        
        print("🚀 Début de l'entraînement du modèle de coût...")
        
        # Préparer les features pour chaque ligne
        X_list = []
        y_list = []
        
        for idx, row in data.iterrows():
            try:
                # Adapter aux noms de colonnes du dataset tunisien
                features = self.feature_engineering.prepare_features({
                    'surface': row.get('surface', 100),
                    'type_projet': row.get('type_projet', 'construction_neuve'),
                    'niveau_finition': row.get('niveau_finition', 'standard'),
                    'gouvernorat': row.get('gouvernorat', row.get('code_postal', '')),
                    'nombre_etages': row.get('nb_etages', row.get('nombre_etages', 1)),
                    'nombre_pieces': row.get('nb_pieces', row.get('nombre_pieces', 4)),
                    'mois_debut': row.get('mois_debut', 6),
                })
                X_list.append(features.flatten())
                y_list.append(row[target_col])
            except Exception as e:
                print(f"⚠️ Erreur ligne {idx}: {e}")
                continue
        
        if len(X_list) < 10:
            print(f"⚠️ Pas assez de données pour l'entraînement ({len(X_list)} échantillons)")
            return {}
        
        X = np.array(X_list)
        y = np.array(y_list)
        
        # Split train/test
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        # Créer et entraîner le modèle
        self.model = GradientBoostingRegressor(
            n_estimators=100,
            max_depth=5,
            learning_rate=0.1,
            min_samples_split=5,
            random_state=42
        )
        
        self.model.fit(X_train, y_train)
        
        # Évaluer
        y_pred = self.model.predict(X_test)
        
        metrics = {
            'mae': mean_absolute_error(y_test, y_pred),
            'rmse': np.sqrt(mean_squared_error(y_test, y_pred)),
            'r2': r2_score(y_test, y_pred),
            'n_samples': len(X),
            'n_features': X.shape[1],
        }
        
        # Cross-validation
        cv_scores = cross_val_score(self.model, X, y, cv=5, scoring='r2')
        metrics['cv_r2_mean'] = cv_scores.mean()
        metrics['cv_r2_std'] = cv_scores.std()
        
        print(f"\n📊 Résultats de l'entraînement:")
        print(f"   Échantillons: {metrics['n_samples']}")
        print(f"   MAE: {metrics['mae']:,.2f} €")
        print(f"   RMSE: {metrics['rmse']:,.2f} €")
        print(f"   R²: {metrics['r2']:.3f}")
        print(f"   CV R² (5-fold): {metrics['cv_r2_mean']:.3f} ± {metrics['cv_r2_std']:.3f}")
        
        # Sauvegarder
        self.metadata = {
            'version': datetime.now().strftime('%Y%m%d_%H%M%S'),
            'trained_at': datetime.now().isoformat(),
            'metrics': metrics,
            'feature_names': self.feature_engineering.get_feature_names(),
        }
        self._save_model()
        
        return metrics
    
    def _save_model(self):
        """Sauvegarde le modèle entraîné"""
        os.makedirs(MODELS_DIR, exist_ok=True)
        
        model_path = os.path.join(MODELS_DIR, self.MODEL_FILE)
        metadata_path = os.path.join(MODELS_DIR, self.METADATA_FILE)
        
        with open(model_path, 'wb') as f:
            pickle.dump(self.model, f)
        
        with open(metadata_path, 'w') as f:
            json.dump(self.metadata, f, indent=2, default=str)
        
        print(f"💾 Modèle sauvegardé dans: {MODELS_DIR}")
    
    def predict(self, 
                surface: int,
                type_projet: str = 'construction_neuve',
                niveau_finition: str = 'standard',
                code_postal: str = '',
                nombre_etages: int = 1,
                nombre_pieces: int = 4,
                mois_debut: int = None) -> PredictionResult:
        """
        Prédit le coût d'un projet.
        
        Returns:
            PredictionResult avec les prédictions
        """
        if mois_debut is None:
            mois_debut = datetime.now().month
        
        # Préparer les features
        features = self.feature_engineering.prepare_features({
            'surface': surface,
            'type_projet': type_projet,
            'niveau_finition': niveau_finition,
            'code_postal': code_postal,
            'nombre_etages': nombre_etages,
            'nombre_pieces': nombre_pieces,
            'mois_debut': mois_debut,
        })
        
        if self.model is not None:
            # Utiliser le modèle ML
            cout_predit = self.model.predict(features)[0]
            
            # Intervalle de confiance (estimation basée sur les métriques)
            rmse = self.metadata.get('metrics', {}).get('rmse', cout_predit * 0.15)
            marge = min(rmse * 1.5, cout_predit * 0.20)  # Max 20%
            
            return PredictionResult(
                cout_predit=round(cout_predit, 2),
                cout_min=round(max(0, cout_predit - marge), 2),
                cout_max=round(cout_predit + marge, 2),
                duree_jours=self._estimer_duree(surface, type_projet),
                nb_ouvriers=self._estimer_ouvriers(surface),
                confiance=min(0.95, self.metadata.get('metrics', {}).get('r2', 0.7)),
                source='ml_model',
                model_version=self.metadata.get('version', 'unknown'),
            )
        else:
            # Fallback vers le modèle basé sur règles
            return self._fallback_predict(
                surface, type_projet, niveau_finition, 
                code_postal, nombre_etages
            )
    
    def _fallback_predict(self, surface, type_projet, niveau_finition, 
                          code_postal, nombre_etages) -> PredictionResult:
        """Fallback vers les règles métier"""
        from .estimator import ProjectEstimator
        
        estimator = ProjectEstimator()
        result = estimator.estimate(
            surface=surface,
            type_projet=type_projet,
            niveau_finition=niveau_finition,
            code_postal=code_postal,
            nombre_etages=nombre_etages,
        )
        
        return PredictionResult(
            cout_predit=float(result.cout_moyen),
            cout_min=float(result.cout_min),
            cout_max=float(result.cout_max),
            duree_jours=result.duree_jours,
            nb_ouvriers=result.nb_ouvriers,
            confiance=result.confiance,
            source='rules_based',
            model_version='v1.0',
        )
    
    def _estimer_duree(self, surface: int, type_projet: str) -> int:
        """
        Estime la durée en jours basée sur les statistiques du dataset tunisien.
        Corrélation surface/durée = 0.71 dans le dataset.
        """
        # Durée moyenne par type de projet (basée sur le dataset réel)
        duree_moyenne = {
            'appartement': 22,
            'commercial': 31,
            'construction_neuve': 35,
            'extension': 20,
            'industriel': 94,
            'renovation': 21,
            'villa': 83,
            'gros_oeuvre': 25,
            'second_oeuvre': 18,
        }
        
        # Surface moyenne par type (pour ajustement)
        surface_moyenne = {
            'appartement': 120,
            'commercial': 150,
            'construction_neuve': 180,
            'extension': 50,
            'industriel': 600,
            'renovation': 80,
            'villa': 280,
            'gros_oeuvre': 200,
            'second_oeuvre': 100,
        }
        
        duree_base = duree_moyenne.get(type_projet, 35)
        surf_ref = surface_moyenne.get(type_projet, 150)
        
        # Ajuster selon la surface (facteur 0.71 de corrélation)
        facteur_surface = (surface / surf_ref) ** 0.5  # Racine carrée pour éviter les extrêmes
        duree_ajustee = duree_base * facteur_surface
        
        # Limites raisonnables
        return max(20, min(365, int(duree_ajustee)))
    
    def _estimer_ouvriers(self, surface: int) -> int:
        """Estime le nombre d'ouvriers nécessaires"""
        return max(2, min(20, surface // 40))


class ConstructorRecommender:
    """
    Système de recommandation de constructeurs.
    Score basé sur: distance, spécialité, réputation, disponibilité.
    """
    
    def __init__(self):
        self.weights = {
            'distance': 0.30,
            'specialite': 0.25,
            'reputation': 0.25,
            'performance': 0.20,
        }
    
    def recommend(self, 
                  latitude: float,
                  longitude: float,
                  type_projet: str,
                  budget: float = None,
                  limit: int = 10) -> list:
        """
        Recommande les meilleurs constructeurs pour un projet.
        
        Returns:
            Liste de (ConstructeurProfile, score, details)
        """
        from users.models import ConstructeurProfile
        from homepage.utils import calculer_distance
        
        constructeurs = ConstructeurProfile.objects.filter(
            est_visible=True,
            user__latitude__isnull=False,
            user__longitude__isnull=False,
        ).select_related('user')
        
        recommendations = []
        
        for profile in constructeurs:
            # Calculer la distance
            distance = calculer_distance(
                latitude, longitude,
                float(profile.user.latitude),
                float(profile.user.longitude)
            )
            
            # Vérifier le rayon d'intervention
            if distance > profile.rayon_intervention:
                continue
            
            # Calculer les scores
            scores = {}
            
            # Score distance (inverse, plus proche = meilleur)
            scores['distance'] = max(0, 1 - (distance / profile.rayon_intervention))
            
            # Score spécialité
            if self._match_specialite(profile.specialite_principale, type_projet):
                scores['specialite'] = 1.0
            elif profile.specialite_principale == 'tous_corps':
                scores['specialite'] = 0.7
            else:
                scores['specialite'] = 0.3
            
            # Score réputation
            note = profile.note_moyenne or 0
            nb_avis = profile.nombre_avis or 0
            scores['reputation'] = (note / 5) * min(1, nb_avis / 10)
            
            # Score performance (basé sur les projets terminés)
            scores['performance'] = min(1, profile.projets_realises / 20)
            
            # Score final pondéré
            final_score = sum(
                scores[k] * self.weights[k] 
                for k in self.weights
            )
            
            # Bonus vérifié
            if profile.est_verifie:
                final_score *= 1.1
            
            recommendations.append({
                'profile': profile,
                'score': round(final_score, 3),
                'distance': round(distance, 1),
                'scores_detail': scores,
            })
        
        # Trier par score décroissant
        recommendations.sort(key=lambda x: x['score'], reverse=True)
        
        return recommendations[:limit]
    
    def _match_specialite(self, specialite: str, type_projet: str) -> bool:
        """Vérifie si la spécialité correspond au type de projet"""
        mapping = {
            'construction_neuve': ['construction_neuve', 'tous_corps'],
            'renovation': ['renovation', 'tous_corps'],
            'extension': ['extension', 'construction_neuve', 'tous_corps'],
            'gros_oeuvre': ['gros_oeuvre', 'tous_corps'],
            'second_oeuvre': ['second_oeuvre', 'tous_corps'],
        }
        return specialite in mapping.get(type_projet, [])


# Instance globale du prédicteur
_cost_predictor = None

def get_cost_predictor() -> CostPredictor:
    """Retourne l'instance singleton du prédicteur"""
    global _cost_predictor
    if _cost_predictor is None:
        _cost_predictor = CostPredictor()
    return _cost_predictor
