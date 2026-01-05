"""
Script pour générer et importer des données de construction tunisiennes.

Ce module permet:
1. De générer des données synthétiques basées sur les prix réels du marché tunisien
2. D'importer des datasets Kaggle (House Pricing in Tunisia, etc.)
3. D'entraîner le modèle ML avec ces données

Utilisation:
    python manage.py shell
    >>> from ai_module.tunisia_dataset import TunisiaDatasetGenerator
    >>> generator = TunisiaDatasetGenerator()
    >>> df = generator.generate_synthetic_dataset(n_samples=500)
    >>> generator.save_dataset(df, 'tunisia_construction_data.csv')
"""

import os
import random
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional


class TunisiaDatasetGenerator:
    """
    Générateur de données de construction pour la Tunisie.
    Basé sur les prix réels du marché tunisien 2024-2025.
    """
    
    # Gouvernorats tunisiens avec leurs caractéristiques
    GOUVERNORATS = {
        # Grand Tunis
        'tunis': {'coef': 1.35, 'population': 1056247, 'zone': 'grand_tunis'},
        'ariana': {'coef': 1.30, 'population': 576088, 'zone': 'grand_tunis'},
        'ben_arous': {'coef': 1.25, 'population': 631842, 'zone': 'grand_tunis'},
        'manouba': {'coef': 1.20, 'population': 379518, 'zone': 'grand_tunis'},
        
        # Côtes touristiques
        'sousse': {'coef': 1.20, 'population': 674971, 'zone': 'cote'},
        'monastir': {'coef': 1.15, 'population': 548828, 'zone': 'cote'},
        'nabeul': {'coef': 1.15, 'population': 787920, 'zone': 'cote'},
        'sfax': {'coef': 1.15, 'population': 955421, 'zone': 'cote'},
        'mahdia': {'coef': 1.10, 'population': 410812, 'zone': 'cote'},
        'bizerte': {'coef': 1.10, 'population': 568219, 'zone': 'cote'},
        'gabes': {'coef': 1.05, 'population': 374300, 'zone': 'cote'},
        
        # Intérieur
        'kairouan': {'coef': 1.00, 'population': 570559, 'zone': 'interieur'},
        'kasserine': {'coef': 0.95, 'population': 439243, 'zone': 'interieur'},
        'sidi_bouzid': {'coef': 0.95, 'population': 429912, 'zone': 'interieur'},
        'gafsa': {'coef': 1.00, 'population': 337331, 'zone': 'interieur'},
        'beja': {'coef': 0.95, 'population': 303032, 'zone': 'interieur'},
        'jendouba': {'coef': 0.95, 'population': 401477, 'zone': 'interieur'},
        'kef': {'coef': 0.95, 'population': 243156, 'zone': 'interieur'},
        'siliana': {'coef': 0.95, 'population': 223087, 'zone': 'interieur'},
        'zaghouan': {'coef': 1.00, 'population': 176945, 'zone': 'interieur'},
        
        # Sud
        'medenine': {'coef': 1.00, 'population': 479520, 'zone': 'sud'},
        'tataouine': {'coef': 0.95, 'population': 149453, 'zone': 'sud'},
        'tozeur': {'coef': 1.00, 'population': 107912, 'zone': 'sud'},
        'kebili': {'coef': 0.95, 'population': 156961, 'zone': 'sud'},
    }
    
    # Prix de base au m² en TND (Dinar Tunisien) - 2024-2025
    PRIX_M2_BASE = {
        'construction_neuve': {'min': 1000, 'max': 1400, 'default': 1200},
        'renovation': {'min': 600, 'max': 1000, 'default': 800},
        'extension': {'min': 800, 'max': 1200, 'default': 1000},
        'gros_oeuvre': {'min': 400, 'max': 600, 'default': 500},
        'second_oeuvre': {'min': 300, 'max': 500, 'default': 400},
        'villa': {'min': 1300, 'max': 1800, 'default': 1500},
        'appartement': {'min': 900, 'max': 1300, 'default': 1100},
        'commercial': {'min': 700, 'max': 1100, 'default': 900},
        'industriel': {'min': 450, 'max': 750, 'default': 600},
    }
    
    # Coefficients de finition
    NIVEAUX_FINITION = {
        'economique': 0.70,
        'standard': 1.00,
        'premium': 1.40,
        'luxe': 2.00,
    }
    
    # Distribution des types de projets (basée sur le marché tunisien)
    TYPE_PROJET_DISTRIBUTION = {
        'construction_neuve': 0.25,
        'renovation': 0.20,
        'extension': 0.10,
        'villa': 0.15,
        'appartement': 0.20,
        'commercial': 0.05,
        'industriel': 0.05,
    }
    
    def __init__(self, seed: int = 42):
        """Initialise le générateur avec une graine pour la reproductibilité."""
        random.seed(seed)
        np.random.seed(seed)
    
    def _sample_gouvernorat(self) -> str:
        """Échantillonne un gouvernorat selon la population."""
        gouvernorats = list(self.GOUVERNORATS.keys())
        populations = [self.GOUVERNORATS[g]['population'] for g in gouvernorats]
        total_pop = sum(populations)
        probs = [p / total_pop for p in populations]
        return np.random.choice(gouvernorats, p=probs)
    
    def _sample_type_projet(self) -> str:
        """Échantillonne un type de projet selon la distribution."""
        types = list(self.TYPE_PROJET_DISTRIBUTION.keys())
        probs = list(self.TYPE_PROJET_DISTRIBUTION.values())
        return np.random.choice(types, p=probs)
    
    def _sample_niveau_finition(self, type_projet: str, gouvernorat: str) -> str:
        """Échantillonne un niveau de finition basé sur le contexte."""
        zone = self.GOUVERNORATS[gouvernorat]['zone']
        
        # Zones riches → plus de premium/luxe
        if zone == 'grand_tunis' and type_projet in ['villa', 'appartement']:
            probs = [0.10, 0.40, 0.35, 0.15]  # eco, std, prem, luxe
        elif zone == 'cote':
            probs = [0.15, 0.50, 0.25, 0.10]
        elif zone == 'interieur':
            probs = [0.35, 0.50, 0.12, 0.03]
        else:  # sud
            probs = [0.30, 0.55, 0.12, 0.03]
        
        return np.random.choice(
            ['economique', 'standard', 'premium', 'luxe'],
            p=probs
        )
    
    def _sample_surface(self, type_projet: str) -> int:
        """Échantillonne une surface réaliste selon le type de projet."""
        surfaces = {
            'construction_neuve': (80, 300),
            'renovation': (50, 200),
            'extension': (20, 80),
            'villa': (150, 500),
            'appartement': (60, 180),
            'commercial': (50, 500),
            'industriel': (200, 2000),
            'gros_oeuvre': (100, 400),
            'second_oeuvre': (80, 300),
        }
        min_s, max_s = surfaces.get(type_projet, (80, 200))
        # Distribution log-normale pour des surfaces réalistes
        mean = np.log((min_s + max_s) / 2)
        sigma = 0.4
        surface = int(np.exp(np.random.normal(mean, sigma)))
        return max(min_s, min(max_s, surface))
    
    def _calculate_cost(
        self,
        surface: int,
        type_projet: str,
        niveau_finition: str,
        gouvernorat: str,
        nb_etages: int = 1,
        add_noise: bool = True
    ) -> float:
        """Calcule le coût réaliste d'un projet."""
        
        # Prix de base au m²
        prix_info = self.PRIX_M2_BASE.get(type_projet, self.PRIX_M2_BASE['construction_neuve'])
        prix_m2 = random.uniform(prix_info['min'], prix_info['max'])
        
        # Coefficient de finition
        coef_finition = self.NIVEAUX_FINITION.get(niveau_finition, 1.0)
        
        # Coefficient régional
        coef_regional = self.GOUVERNORATS[gouvernorat]['coef']
        
        # Coefficient étages (+5% par étage supplémentaire)
        coef_etages = 1 + (nb_etages - 1) * 0.05
        
        # Coût de base
        cout = surface * prix_m2 * coef_finition * coef_regional * coef_etages
        
        # Ajouter du bruit réaliste (±10%)
        if add_noise:
            noise = np.random.normal(1.0, 0.10)
            cout *= max(0.8, min(1.2, noise))
        
        return round(cout, 2)
    
    def _calculate_duration(
        self,
        surface: int,
        type_projet: str,
        niveau_finition: str,
        nb_etages: int = 1
    ) -> int:
        """Calcule la durée réaliste d'un projet en jours."""
        
        # Base: surface / productivité journalière
        productivite = {
            'construction_neuve': 6,
            'renovation': 10,
            'extension': 12,
            'villa': 5,
            'appartement': 8,
            'commercial': 10,
            'industriel': 15,
            'gros_oeuvre': 12,
            'second_oeuvre': 15,
        }
        
        prod = productivite.get(type_projet, 8)
        duree_base = surface / prod
        
        # Coefficient finition
        coef_finition = {
            'economique': 0.8,
            'standard': 1.0,
            'premium': 1.3,
            'luxe': 1.6,
        }
        duree_base *= coef_finition.get(niveau_finition, 1.0)
        
        # Coefficient étages
        duree_base *= (1 + (nb_etages - 1) * 0.15)
        
        # Minimum 20 jours, avec du bruit
        duree = max(20, int(duree_base * random.uniform(0.85, 1.15)))
        
        return duree
    
    def generate_sample(self) -> Dict[str, Any]:
        """Génère un échantillon de données de construction."""
        
        gouvernorat = self._sample_gouvernorat()
        type_projet = self._sample_type_projet()
        niveau_finition = self._sample_niveau_finition(type_projet, gouvernorat)
        surface = self._sample_surface(type_projet)
        nb_etages = random.choices([1, 2, 3, 4], weights=[0.5, 0.35, 0.12, 0.03])[0]
        nb_pieces = max(1, int(surface / random.uniform(15, 25)))
        
        # Date de début aléatoire dans les 3 dernières années
        date_debut = datetime.now() - timedelta(days=random.randint(30, 1095))
        
        cout_reel = self._calculate_cost(
            surface, type_projet, niveau_finition, gouvernorat, nb_etages
        )
        
        duree_reelle = self._calculate_duration(
            surface, type_projet, niveau_finition, nb_etages
        )
        
        # Budget prévu (généralement sous-estimé de 5-20%)
        budget_prevu = cout_reel * random.uniform(0.80, 0.95)
        
        return {
            'gouvernorat': gouvernorat,
            'zone': self.GOUVERNORATS[gouvernorat]['zone'],
            'type_projet': type_projet,
            'niveau_finition': niveau_finition,
            'surface': surface,
            'nb_etages': nb_etages,
            'nb_pieces': nb_pieces,
            'mois_debut': date_debut.month,
            'annee_debut': date_debut.year,
            'date_debut': date_debut.strftime('%Y-%m-%d'),
            'budget_prevu': round(budget_prevu, 2),
            'cout_reel': cout_reel,
            'duree_jours': duree_reelle,
            'duree_mois': round(duree_reelle / 30, 1),
            'coef_regional': self.GOUVERNORATS[gouvernorat]['coef'],
        }
    
    def generate_synthetic_dataset(self, n_samples: int = 500) -> pd.DataFrame:
        """
        Génère un dataset synthétique de n_samples projets de construction.
        
        Args:
            n_samples: Nombre d'échantillons à générer
            
        Returns:
            DataFrame avec les données générées
        """
        print(f"🏗️ Génération de {n_samples} échantillons de données tunisiennes...")
        
        samples = [self.generate_sample() for _ in range(n_samples)]
        df = pd.DataFrame(samples)
        
        print(f"✅ Dataset généré avec {len(df)} échantillons")
        print(f"   - Gouvernorats: {df['gouvernorat'].nunique()}")
        print(f"   - Types de projets: {df['type_projet'].nunique()}")
        print(f"   - Surface moyenne: {df['surface'].mean():.0f} m²")
        print(f"   - Coût moyen: {df['cout_reel'].mean():,.0f} TND")
        
        return df
    
    def save_dataset(self, df: pd.DataFrame, filename: str = 'tunisia_construction_data.csv'):
        """Sauvegarde le dataset en CSV."""
        output_dir = os.path.join(os.path.dirname(__file__), 'ml_models')
        os.makedirs(output_dir, exist_ok=True)
        
        filepath = os.path.join(output_dir, filename)
        df.to_csv(filepath, index=False, encoding='utf-8')
        print(f"💾 Dataset sauvegardé: {filepath}")
        return filepath
    
    def load_kaggle_dataset(self, filepath: str) -> pd.DataFrame:
        """
        Charge et adapte un dataset Kaggle tunisien.
        
        Compatible avec:
        - House Pricing in Tunisia (Samer Makni)
        - Tunisia Real Estate (Ali Mekni)
        - Property Prices in Tunisia (Ghassen Chaabouni)
        
        Args:
            filepath: Chemin vers le fichier CSV
            
        Returns:
            DataFrame adapté pour l'entraînement
        """
        print(f"📂 Chargement du dataset: {filepath}")
        df = pd.read_csv(filepath)
        
        # Mapping des colonnes courantes des datasets Kaggle
        column_mappings = {
            # Surface
            'surface': 'surface',
            'area': 'surface',
            'superficie': 'surface',
            'size': 'surface',
            
            # Prix
            'price': 'cout_reel',
            'prix': 'cout_reel',
            'price_tnd': 'cout_reel',
            
            # Localisation
            'location': 'gouvernorat',
            'city': 'gouvernorat',
            'region': 'gouvernorat',
            'governorate': 'gouvernorat',
            'delegation': 'gouvernorat',
            
            # Type
            'type': 'type_projet',
            'property_type': 'type_projet',
            'category': 'type_projet',
            
            # Pièces
            'rooms': 'nb_pieces',
            'pieces': 'nb_pieces',
            'bedrooms': 'nb_pieces',
            'chambres': 'nb_pieces',
        }
        
        # Renommer les colonnes
        for old_name, new_name in column_mappings.items():
            if old_name in df.columns and new_name not in df.columns:
                df = df.rename(columns={old_name: new_name})
        
        print(f"✅ Dataset chargé: {len(df)} lignes")
        return df


def train_model_with_tunisia_data(n_samples: int = 500):
    """
    Génère des données tunisiennes et entraîne le modèle ML.
    
    Usage:
        python manage.py shell
        >>> from ai_module.tunisia_dataset import train_model_with_tunisia_data
        >>> train_model_with_tunisia_data(500)
    """
    from ai_module.ml_predictor import CostPredictor
    
    # Générer les données
    generator = TunisiaDatasetGenerator()
    df = generator.generate_synthetic_dataset(n_samples)
    generator.save_dataset(df)
    
    # Entraîner le modèle
    predictor = CostPredictor()
    metrics = predictor.train(df, target_col='cout_reel')
    
    print("\n🎯 Modèle entraîné avec succès!")
    print(f"   R² Score: {metrics.get('r2', 0):.3f}")
    print(f"   MAE: {metrics.get('mae', 0):,.0f} TND")
    
    return metrics
