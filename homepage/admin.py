from django.contrib import admin
from .models import TypeProjet, ServiceDevis, DevisRequest, ReponseDevis


@admin.register(TypeProjet)
class TypeProjetAdmin(admin.ModelAdmin):
    list_display = ['nom', 'coefficient_prix_m2', 'coefficient_duree', 'icone']
    search_fields = ['nom']


@admin.register(ServiceDevis)
class ServiceDevisAdmin(admin.ModelAdmin):
    list_display = ['nom', 'prix_m2_base', 'duree_base', 'est_actif']
    list_filter = ['est_actif']
    search_fields = ['nom']


@admin.register(DevisRequest)
class DevisRequestAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'nom_complet', 'email', 'ville', 
        'surface', 'statut', 'estimation_moyenne', 'date_creation'
    ]
    list_filter = ['statut', 'niveau_finition', 'type_projet', 'date_creation']
    search_fields = ['nom', 'prenom', 'email', 'ville', 'adresse']
    readonly_fields = [
        'estimation_cout_min', 'estimation_cout_max', 
        'estimation_duree', 'estimation_ouvriers',
        'date_creation', 'date_modification', 'ip_address'
    ]
    date_hierarchy = 'date_creation'
    
    fieldsets = (
        ('Contact', {
            'fields': ('nom', 'prenom', 'email', 'telephone', 'utilisateur')
        }),
        ('Localisation', {
            'fields': ('adresse', 'ville', 'code_postal', 'latitude', 'longitude')
        }),
        ('Projet', {
            'fields': (
                'type_projet', 'surface', 'nombre_pieces', 'nombre_etages',
                'niveau_finition', 'services_demandes', 'description_projet'
            )
        }),
        ('Préférences', {
            'fields': ('budget_max', 'date_debut_souhaitee', 'delai_souhaite')
        }),
        ('Estimation AI', {
            'fields': (
                'estimation_cout_min', 'estimation_cout_max',
                'estimation_duree', 'estimation_ouvriers'
            ),
            'classes': ('collapse',)
        }),
        ('Suivi', {
            'fields': ('statut', 'constructeurs_contactes')
        }),
        ('Métadonnées', {
            'fields': ('date_creation', 'date_modification', 'ip_address', 'source'),
            'classes': ('collapse',)
        }),
    )
    
    def nom_complet(self, obj):
        return f"{obj.prenom} {obj.nom}"
    nom_complet.short_description = "Client"


@admin.register(ReponseDevis)
class ReponseDevisAdmin(admin.ModelAdmin):
    list_display = ['demande', 'constructeur', 'montant_propose', 'delai_propose', 'est_accepte', 'date_creation']
    list_filter = ['est_accepte', 'date_creation']
    search_fields = ['demande__nom', 'constructeur__nom_entreprise']
