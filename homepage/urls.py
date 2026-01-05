from django.urls import path
from . import views

app_name = 'homepage'

urlpatterns = [
    # Page d'accueil publique
    path('', views.landing_page, name='landing'),
    
    # Recherche de constructeurs
    path('recherche/', views.search_constructeurs, name='search'),
    
    # Profil public constructeur
    path('constructeur/<int:pk>/', views.constructeur_profile_public, name='constructeur_profile'),
    
    # Formulaire de devis simplifié (basé sur le dataset ML)
    path('devis/', views.devis_simple, name='devis_form'),
    path('devis/simple/', views.devis_simple, name='devis_simple'),
    
    # API estimation AJAX
    path('api/estimation/', views.api_estimation_simple, name='api_estimation'),
    path('api/estimation-simple/', views.api_estimation_simple, name='api_estimation_simple'),
]
