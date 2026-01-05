from django.contrib import admin
from .models import Worker


@admin.register(Worker)
class WorkerAdmin(admin.ModelAdmin):
    """Administration du modèle Worker."""

    list_display = (
        'nom',
        'prenom',
        'poste',
        'constructeur',
        'date_embauche',
        'actif',
        'nombre_chantiers',
    )

    list_filter = ('poste', 'actif', 'constructeur', 'date_embauche')

    search_fields = ('nom', 'prenom', 'poste', 'telephone', 'email')

    list_editable = ('actif',)

    filter_horizontal = ('chantiers',)  # ✅ Widget pour ManyToMany

    fieldsets = (
        ('Informations personnelles', {
            'fields': ('nom', 'prenom', 'telephone', 'email')
        }),
        ('Emploi', {
            'fields': ('poste', 'date_embauche', 'constructeur', 'actif')
        }),
        ('Affectations', {
            'fields': ('chantiers',)
        }),
    )

    def nombre_chantiers(self, obj):
        """Retourne le nombre de chantiers affectés."""
        return obj.chantiers.count()
    nombre_chantiers.short_description = "Nb chantiers"
