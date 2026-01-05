"""
Commande Django pour exporter les données d'entraînement.

Usage:
    python manage.py export_ai_data
    python manage.py export_ai_data --output /path/to/folder
"""

from django.core.management.base import BaseCommand
from ai_module.data_collector import DataCollector


class Command(BaseCommand):
    help = 'Exporte les données pour l\'entraînement des modèles ML en CSV'

    def add_arguments(self, parser):
        parser.add_argument(
            '--output',
            type=str,
            default=None,
            help='Répertoire de sortie (défaut: ai_module/data/)',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE('\n📦 BuildSmart - Export des données AI\n'))
        self.stdout.write('=' * 50)
        
        output_dir = options.get('output')
        
        self.stdout.write('\n📊 Collecte et export des données...\n')
        
        try:
            DataCollector.export_training_data(output_dir)
            self.stdout.write(self.style.SUCCESS('\n✅ Export terminé avec succès!'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'\n❌ Erreur: {e}'))
        
        self.stdout.write('\n' + '=' * 50)
