from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, ConstructeurProfile


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'role', 'ville', 'is_staff', 'date_joined')
    list_filter = ('role', 'is_staff', 'is_active')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'ville')
    ordering = ('-date_joined',)
    
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Informations BuildSmart', {
            'fields': ('role', 'phone', 'address', 'ville', 'code_postal', 'latitude', 'longitude')
        }),
    )
    
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Informations BuildSmart', {
            'fields': ('role', 'phone', 'ville', 'code_postal')
        }),
    )


class ConstructeurProfileInline(admin.StackedInline):
    model = ConstructeurProfile
    can_delete = False
    verbose_name_plural = 'Profil Constructeur'


@admin.register(ConstructeurProfile)
class ConstructeurProfileAdmin(admin.ModelAdmin):
    list_display = [
        'nom_entreprise', 'user', 'specialite_principale', 
        'rayon_intervention', 'est_visible', 'est_verifie', 
        'projets_realises', 'annees_experience'
    ]
    list_filter = ['specialite_principale', 'est_visible', 'est_verifie']
    search_fields = ['nom_entreprise', 'user__username', 'user__email', 'siret']
    list_editable = ['est_visible', 'est_verifie']
    
    fieldsets = (
        ('Utilisateur', {
            'fields': ('user',)
        }),
        ('Entreprise', {
            'fields': ('nom_entreprise', 'siret', 'description', 'logo')
        }),
        ('Spécialité & Zone', {
            'fields': ('specialite_principale', 'rayon_intervention')
        }),
        ('Statistiques', {
            'fields': ('annees_experience', 'projets_realises')
        }),
        ('Visibilité', {
            'fields': ('est_visible', 'est_verifie')
        }),
    )
