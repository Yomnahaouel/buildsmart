"""
Collecteur de données pour l'entraînement des modèles ML.
Extrait les données historiques des chantiers, ouvriers et présences.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from django.db.models import Avg, Count, Sum, F, Q
from django.db.models.functions import ExtractMonth, ExtractYear


class DataCollector:
    """
    Collecte et prépare les données pour les modèles ML.
    Fournit des DataFrames prêts pour l'entraînement.
    """
    
    @staticmethod
    def get_chantiers_dataset():
        """
        Récupère tous les chantiers terminés avec leurs données réelles.
        C'est la source principale pour entraîner le modèle de coût.
        
        Returns:
            pd.DataFrame avec les features et targets
        """
        from projects.models import Chantier
        from workers.models import Worker
        from attendance.models import Attendance
        
        chantiers = Chantier.objects.filter(
            statut='termine',
            date_fin_reelle__isnull=False,
        ).select_related('client', 'constructeur')
        
        data = []
        for c in chantiers:
            try:
                # Calculer la durée réelle en jours
                duree_reelle = (c.date_fin_reelle - c.date_debut).days
                
                # Durée prévue
                duree_prevue = None
                if c.date_fin_prevue:
                    duree_prevue = (c.date_fin_prevue - c.date_debut).days
                
                # Compter les ouvriers affectés
                nb_ouvriers = c.workers.count()
                
                # Analyse des présences
                attendances = Attendance.objects.filter(chantier=c)
                total_att = attendances.count()
                presents = attendances.filter(status='present').count()
                retards = attendances.filter(status='retard').count()
                absents = attendances.filter(status='absent').count()
                
                taux_presence = (presents / total_att * 100) if total_att > 0 else 0
                taux_retard = (retards / total_att * 100) if total_att > 0 else 0
                
                # Heures totales travaillées
                heures_totales = sum(
                    a.heures_travaillees or 0 
                    for a in attendances if a.heures_travaillees
                )
                
                # Coûts
                budget_prevu = float(c.budget_prevu) if c.budget_prevu else 0
                cout_reel = float(c.cout_actuel) if c.cout_actuel else 0
                
                # Extraire département du code postal
                departement = c.code_postal[:2] if c.code_postal else '00'
                
                data.append({
                    # Identifiants
                    'chantier_id': c.id,
                    'constructeur_id': c.constructeur_id,
                    
                    # Features géographiques (adapté pour la Tunisie)
                    'ville': c.ville or '',
                    'code_postal': c.code_postal or '',
                    'gouvernorat': DataCollector._extract_gouvernorat(c.code_postal, c.ville),
                    
                    # Features temporelles
                    'date_debut': c.date_debut,
                    'mois_debut': c.date_debut.month,
                    'annee': c.date_debut.year,
                    'saison': DataCollector._get_saison(c.date_debut.month),
                    
                    # Features projet (à enrichir avec plus de données)
                    'priorite': c.priorite,
                    
                    # Features équipe
                    'nb_ouvriers': nb_ouvriers,
                    'taux_presence': round(taux_presence, 2),
                    'taux_retard': round(taux_retard, 2),
                    'heures_totales': heures_totales,
                    
                    # Targets / Variables à prédire
                    'budget_prevu': budget_prevu,
                    'cout_reel': cout_reel,
                    'ecart_cout': cout_reel - budget_prevu,
                    'ecart_cout_pct': ((cout_reel - budget_prevu) / budget_prevu * 100) if budget_prevu > 0 else 0,
                    'duree_prevue': duree_prevue,
                    'duree_reelle': duree_reelle,
                    'ecart_duree': duree_reelle - (duree_prevue or duree_reelle),
                    'en_retard': duree_reelle > (duree_prevue or duree_reelle),
                    'depassement_budget': cout_reel > budget_prevu if budget_prevu > 0 else False,
                })
            except Exception as e:
                print(f"Erreur traitement chantier {c.id}: {e}")
                continue
        
        df = pd.DataFrame(data)
        print(f"📊 {len(df)} chantiers collectés pour l'entraînement")
        return df
    
    @staticmethod
    def get_ouvriers_productivite():
        """
        Analyse la productivité des ouvriers par poste.
        Utile pour optimiser l'affectation des équipes.
        
        Returns:
            pd.DataFrame avec les stats par ouvrier
        """
        from workers.models import Worker
        from attendance.models import Attendance
        
        workers = Worker.objects.filter(actif=True)
        
        data = []
        for w in workers:
            attendances = Attendance.objects.filter(worker=w)
            total = attendances.count()
            
            if total == 0:
                continue
                
            presents = attendances.filter(status='present').count()
            retards = attendances.filter(status='retard').count()
            demi = attendances.filter(status='demi_journee').count()
            
            # Calculer les heures
            heures = attendances.aggregate(
                total=Sum('heures_travaillees')
            )['total'] or 0
            
            # Nombre de chantiers
            nb_chantiers = w.chantiers.count()
            chantiers_termines = w.chantiers.filter(statut='termine').count()
            
            data.append({
                'worker_id': w.id,
                'poste': w.poste,
                'constructeur_id': w.constructeur_id,
                'salaire_journalier': float(w.salaire_journalier) if w.salaire_journalier else 0,
                'date_embauche': w.date_embauche,
                'anciennete_jours': (datetime.now().date() - w.date_embauche).days if w.date_embauche else 0,
                
                # Métriques de présence
                'nb_jours_total': total,
                'nb_jours_present': presents,
                'nb_retards': retards,
                'nb_demi_journees': demi,
                'taux_presence': round(presents / total * 100, 2),
                'taux_retard': round(retards / total * 100, 2),
                
                # Heures
                'heures_totales': float(heures),
                'heures_par_jour': round(float(heures) / presents, 2) if presents > 0 else 0,
                
                # Expérience
                'nb_chantiers': nb_chantiers,
                'nb_chantiers_termines': chantiers_termines,
            })
        
        df = pd.DataFrame(data)
        print(f"👷 {len(df)} ouvriers analysés")
        return df
    
    @staticmethod
    def get_constructeurs_stats():
        """
        Statistiques par constructeur pour le scoring/recommandation.
        
        Returns:
            pd.DataFrame avec les métriques par constructeur
        """
        from users.models import User, ConstructeurProfile
        from projects.models import Chantier
        from reviews.models import Review
        
        constructeurs = User.objects.filter(role='constructor')
        
        data = []
        for c in constructeurs:
            chantiers = Chantier.objects.filter(constructeur=c)
            termines = chantiers.filter(statut='termine')
            en_cours = chantiers.filter(statut='en_cours')
            
            nb_total = chantiers.count()
            nb_termines = termines.count()
            
            # Calculer le taux de retard
            nb_en_retard = sum(
                1 for ch in termines 
                if ch.date_fin_prevue and ch.date_fin_reelle 
                and ch.date_fin_reelle > ch.date_fin_prevue
            )
            taux_retard = (nb_en_retard / nb_termines * 100) if nb_termines > 0 else 0
            
            # Écart budget moyen
            ecarts = []
            for ch in termines:
                if ch.budget_prevu and ch.budget_prevu > 0 and ch.cout_actuel:
                    ecart_pct = (float(ch.cout_actuel) - float(ch.budget_prevu)) / float(ch.budget_prevu) * 100
                    ecarts.append(ecart_pct)
            ecart_budget_moyen = sum(ecarts) / len(ecarts) if ecarts else 0
            
            # Avis
            avis = Review.objects.filter(constructor=c)
            note_moyenne = avis.aggregate(avg=Avg('rating'))['avg'] or 0
            nb_avis = avis.count()
            
            # Profil
            try:
                profile = c.constructeur_profile
                rayon = profile.rayon_intervention
                specialite = profile.specialite_principale
                verifie = profile.est_verifie
            except:
                rayon = 50
                specialite = 'tous_corps'
                verifie = False
            
            data.append({
                'constructeur_id': c.id,
                'username': c.username,
                'ville': c.ville or '',
                'departement': c.code_postal[:2] if c.code_postal else '',
                'latitude': float(c.latitude) if c.latitude else None,
                'longitude': float(c.longitude) if c.longitude else None,
                
                # Métriques activité
                'nb_chantiers_total': nb_total,
                'nb_chantiers_termines': nb_termines,
                'nb_chantiers_en_cours': en_cours.count(),
                
                # Métriques qualité
                'taux_retard': round(taux_retard, 2),
                'ecart_budget_moyen_pct': round(ecart_budget_moyen, 2),
                'note_moyenne': round(note_moyenne, 2),
                'nb_avis': nb_avis,
                
                # Profil
                'rayon_intervention': rayon,
                'specialite': specialite,
                'est_verifie': verifie,
            })
        
        df = pd.DataFrame(data)
        print(f"🏗️ {len(df)} constructeurs analysés")
        return df
    
    @staticmethod
    def get_devis_feedback():
        """
        Récupère les demandes de devis avec leur feedback.
        Compare les estimations AI avec les résultats réels (si disponible).
        
        Returns:
            pd.DataFrame pour améliorer le modèle d'estimation
        """
        from homepage.models import DevisRequest
        
        devis = DevisRequest.objects.all().select_related('type_projet')
        
        data = []
        for d in devis:
            data.append({
                'devis_id': d.id,
                'date_creation': d.date_creation,
                
                # Inputs
                'ville': d.ville,
                'code_postal': d.code_postal,
                'departement': d.code_postal[:2] if d.code_postal else '',
                'surface': d.surface,
                'nombre_pieces': d.nombre_pieces,
                'nombre_etages': d.nombre_etages,
                'niveau_finition': d.niveau_finition,
                'type_projet': d.type_projet.nom if d.type_projet else '',
                
                # Estimations AI
                'estimation_cout_min': float(d.estimation_cout_min) if d.estimation_cout_min else None,
                'estimation_cout_max': float(d.estimation_cout_max) if d.estimation_cout_max else None,
                'estimation_duree': d.estimation_duree,
                
                # Statut
                'statut': d.statut,
                
                # Budget client (si fourni)
                'budget_client': float(d.budget_max) if d.budget_max else None,
            })
        
        df = pd.DataFrame(data)
        print(f"📝 {len(df)} demandes de devis collectées")
        return df
    
    @staticmethod
    def _get_saison(mois: int) -> str:
        """Retourne la saison pour un mois donné"""
        if mois in [12, 1, 2]:
            return 'hiver'
        elif mois in [3, 4, 5]:
            return 'printemps'
        elif mois in [6, 7, 8]:
            return 'ete'
        else:
            return 'automne'
    
    @staticmethod
    def _extract_gouvernorat(code_postal: str, ville: str) -> str:
        """
        Extrait le gouvernorat tunisien à partir du code postal ou de la ville.
        
        Args:
            code_postal: Code postal tunisien (4 chiffres)
            ville: Nom de la ville
            
        Returns:
            Nom du gouvernorat en minuscules
        """
        # Mapping des codes postaux tunisiens vers gouvernorats
        CODE_POSTAL_TO_GOUVERNORAT = {
            '1': 'tunis',
            '2': 'ariana', 
            '20': 'ben_arous',
            '21': 'manouba',
            '30': 'sfax',
            '31': 'kairouan',
            '32': 'tataouine',
            '40': 'sousse',
            '41': 'medenine',
            '42': 'kebili',
            '50': 'monastir',
            '51': 'mahdia',
            '60': 'gabes',
            '61': 'siliana',
            '70': 'bizerte',
            '71': 'kef',
            '80': 'nabeul',
            '81': 'jendouba',
            '90': 'beja',
            '11': 'zaghouan',
            '12': 'kasserine',
            '22': 'gafsa',
            '23': 'tozeur',
            '94': 'sidi_bouzid',
        }
        
        # Mapping des villes vers gouvernorats
        VILLE_TO_GOUVERNORAT = {
            'tunis': 'tunis',
            'ariana': 'ariana',
            'la marsa': 'tunis',
            'carthage': 'tunis',
            'sousse': 'sousse',
            'monastir': 'monastir',
            'mahdia': 'mahdia',
            'sfax': 'sfax',
            'nabeul': 'nabeul',
            'hammamet': 'nabeul',
            'bizerte': 'bizerte',
            'gabes': 'gabes',
            'kairouan': 'kairouan',
            'gafsa': 'gafsa',
            'djerba': 'medenine',
            'tozeur': 'tozeur',
            'ben arous': 'ben_arous',
            'manouba': 'manouba',
        }
        
        # Essayer le code postal d'abord
        if code_postal and len(code_postal) >= 2:
            for prefix_len in [2, 1]:
                prefix = code_postal[:prefix_len]
                if prefix in CODE_POSTAL_TO_GOUVERNORAT:
                    return CODE_POSTAL_TO_GOUVERNORAT[prefix]
        
        # Essayer la ville
        if ville:
            ville_lower = ville.lower().strip()
            if ville_lower in VILLE_TO_GOUVERNORAT:
                return VILLE_TO_GOUVERNORAT[ville_lower]
            # Recherche partielle
            for v, g in VILLE_TO_GOUVERNORAT.items():
                if v in ville_lower or ville_lower in v:
                    return g
        
        return 'default'
    
    @staticmethod
    def export_training_data(output_dir: str = None):
        """
        Exporte toutes les données d'entraînement en CSV.
        
        Args:
            output_dir: Répertoire de sortie (défaut: ai_module/data/)
        """
        import os
        
        if output_dir is None:
            output_dir = os.path.join(os.path.dirname(__file__), 'data')
        
        os.makedirs(output_dir, exist_ok=True)
        
        # Exporter chaque dataset
        datasets = {
            'chantiers': DataCollector.get_chantiers_dataset,
            'ouvriers': DataCollector.get_ouvriers_productivite,
            'constructeurs': DataCollector.get_constructeurs_stats,
            'devis': DataCollector.get_devis_feedback,
        }
        
        for name, func in datasets.items():
            try:
                df = func()
                if not df.empty:
                    filepath = os.path.join(output_dir, f'{name}.csv')
                    df.to_csv(filepath, index=False)
                    print(f"✅ {name}.csv exporté ({len(df)} lignes)")
            except Exception as e:
                print(f"❌ Erreur export {name}: {e}")
        
        print(f"\n📁 Données exportées dans: {output_dir}")
