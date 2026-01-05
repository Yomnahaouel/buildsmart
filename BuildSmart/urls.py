from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Page d'accueil publique (accessible sans login)
    path('', include('homepage.urls')),
    
    # Authentification et espace membre
    path('compte/', include('users.urls')),
    
    # Gestion des ouvriers
    path('workers/', include('workers.urls')),
    
    # Gestion des présences
    path('attendance/', include('attendance.urls')),
    
    # Gestion des chantiers
    path('chantiers/', include('projects.urls')),
    
    # Module AI
    path('ai/', include('ai_module.urls')),
]

# Servir les fichiers media en développement
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
