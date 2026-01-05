"""
Commande Django pour entraîner le modèle ML de prédiction de coûts.

Usage:
    python manage.py train_cost_model
    python manage.py train_cost_model --export-data
    python manage.py train_cost_model --min-samples 50
"""

from django.core.management.base import BaseCommand, CommandError
from ai_module.data_collector import DataCollector
from ai_module.ml_predictor import CostPredictor


class Command(BaseCommand):
    help = 'Entraîne le modèle ML de prédiction de coûts sur les données historiques'

    def add_arguments(self, parser):
        parser.add_argument(
            '--export-data',
            action='store_true',
            help='Exporte les données en CSV avant l\'entraînement',
        )
        parser.add_argument(
            '--min-samples',
            type=int,
            default=10,
            help='Nombre minimum d\'échantillons requis (défaut: 10)',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Affiche les statistiques sans entraîner le modèle',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE('\n🤖 BuildSmart - Entraînement du modèle ML\n'))
        self.stdout.write('=' * 50)
        
        # Collecter les données
        self.stdout.write('\n📊 Collecte des données...')
        
        try:
            df = DataCollector.get_chantiers_dataset()
        except Exception as e:
            raise CommandError(f'Erreur lors de la collecte des données: {e}')
        
        if df.empty:
            self.stdout.write(self.style.WARNING(
                '\n⚠️ Aucun chantier terminé trouvé dans la base de données.'
            ))
            self.stdout.write(
                'Pour entraîner le modèle, vous avez besoin de chantiers '
                'avec statut "terminé" et des données de coût réel.'
            )
            return
        
        # Afficher les statistiques
        self.stdout.write(f'\n📈 Statistiques des données:')
        self.stdout.write(f'   - Chantiers terminés: {len(df)}')
        self.stdout.write(f'   - Budget prévu moyen: {df["budget_prevu"].mean():,.2f} €')
        self.stdout.write(f'   - Coût réel moyen: {df["cout_reel"].mean():,.2f} €')
        self.stdout.write(f'   - Écart moyen: {df["ecart_cout"].mean():,.2f} €')
        self.stdout.write(f'   - Durée réelle moyenne: {df["duree_reelle"].mean():.1f} jours')
        
        # Exporter si demandé
        if options['export_data']:
            self.stdout.write('\n💾 Export des données...')
            DataCollector.export_training_data()
        
        # Vérifier le nombre minimum d'échantillons
        if len(df) < options['min_samples']:
            self.stdout.write(self.style.WARNING(
                f'\n⚠️ Pas assez de données ({len(df)} < {options["min_samples"]})'
            ))
            self.stdout.write(
                'Ajoutez plus de chantiers terminés ou réduisez --min-samples'
            )
            return
        
        if options['dry_run']:
            self.stdout.write(self.style.SUCCESS('\n✅ Dry run terminé - Pas d\'entraînement'))
            return
        
        # Entraîner le modèle
        self.stdout.write('\n🚀 Entraînement du modèle...')
        
        try:
            predictor = CostPredictor()
            metrics = predictor.train(df, target_col='cout_reel')
            
            if metrics:
                self.stdout.write(self.style.SUCCESS('\n✅ Modèle entraîné avec succès!'))
                self.stdout.write(f'\n📊 Métriques:')
                self.stdout.write(f'   - MAE: {metrics["mae"]:,.2f} € (erreur moyenne)')
                self.stdout.write(f'   - RMSE: {metrics["rmse"]:,.2f} € (erreur quadratique)')
                self.stdout.write(f'   - R²: {metrics["r2"]:.3f} (qualité de fit)')
                
                if metrics.get('cv_r2_mean'):
                    self.stdout.write(
                        f'   - Cross-validation R²: {metrics["cv_r2_mean"]:.3f} '
                        f'± {metrics["cv_r2_std"]:.3f}'
                    )
            else:
                self.stdout.write(self.style.ERROR('\n❌ Échec de l\'entraînement'))
                
        except ImportError:
            self.stdout.write(self.style.ERROR(
                '\n❌ scikit-learn non installé. '
                'Exécutez: pip install scikit-learn'
            ))
        except Exception as e:
            raise CommandError(f'Erreur lors de l\'entraînement: {e}')
        
        self.stdout.write('\n' + '=' * 50)
