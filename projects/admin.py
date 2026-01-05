from django.contrib import admin
from .models import Chantier


@admin.register(Chantier)
class ChantierAdmin(admin.ModelAdmin):
    """Administration du modèle Chantier."""

    list_display = (
        'id',
        'nom',
        'client',
        'constructeur',
        'statut',
        'priorite',
        'progression',
        'budget_prevu',
        'cout_actuel',
        'date_debut',
        'date_fin_prevue',
    )

    list_filter = (
        'statut',
        'priorite',
        'date_debut',
        'date_creation',
    )

    search_fields = (
        'nom',
        'description',
        'adresse',
        'ville',
        'client__username',  # ✅ Corrigé: username au lieu de nom
        'constructeur__username',
    )

    list_editable = ('statut', 'priorite', 'progression')

    readonly_fields = ('date_creation', 'date_modification')

    fieldsets = (
        ('Informations générales', {
            'fields': ('nom', 'description', 'adresse', 'ville', 'code_postal')
        }),
        ('Relations', {
            'fields': ('client', 'constructeur')
        }),
        ('Planification', {
            'fields': ('date_debut', 'date_fin_prevue', 'date_fin_reelle', 'statut', 'priorite', 'progression')
        }),
        ('Finances', {
            'fields': ('budget_prevu', 'cout_actuel')
        }),
        ('Métadonnées', {
            'fields': ('date_creation', 'date_modification'),
            'classes': ('collapse',)
        }),
    )

    date_hierarchy = 'date_creation'

    list_per_page = 25
