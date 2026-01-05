from django.urls import path
from . import views

app_name = 'projects'

urlpatterns = [
    # ============================================================
    # URLS CONSTRUCTEUR - GESTION CHANTIERS
    # ============================================================
    path(
        'constructeur/chantiers/',
        views.chantier_list,
        name='chantier_list'
    ),
    path(
        'constructeur/chantiers/add/',
        views.chantier_add,
        name='chantier_add'
    ),
    path(
        'constructeur/chantiers/<int:pk>/',
        views.chantier_detail,
        name='chantier_detail'
    ),
    path(
        'constructeur/chantiers/<int:pk>/modifier/',
        views.chantier_update,
        name='chantier_update'
    ),
    path(
        'constructeur/chantiers/<int:pk>/supprimer/',
        views.chantier_delete,
        name='chantier_delete'
    ),
    
    # ============================================================
    # DASHBOARD CHANTIER (accessible constructeur ET client)
    # ============================================================
    path(
        'dashboard/<int:pk>/',
        views.chantier_dashboard,
        name='chantier_dashboard'
    ),
    path(
        'dashboard/<int:pk>/photos/',
        views.chantier_photos,
        name='chantier_photos'
    ),
    path(
        'dashboard/<int:pk>/photos/<int:photo_id>/supprimer/',
        views.chantier_photo_delete,
        name='chantier_photo_delete'
    ),
    path(
        'dashboard/<int:pk>/presence/',
        views.chantier_attendance,
        name='chantier_attendance'
    ),
    path(
        'dashboard/<int:pk>/ouvriers/',
        views.chantier_workers,
        name='chantier_workers'
    ),
    path(
        'dashboard/<int:pk>/finances/',
        views.chantier_finances,
        name='chantier_finances'
    ),
    path(
        'dashboard/<int:pk>/notes/ajouter/',
        views.chantier_note_add,
        name='chantier_note_add'
    ),

    # ============================================================
    # URLS CLIENT
    # ============================================================
    path(
        'client/chantiers/',
        views.client_chantier_list,
        name='client_chantier_list'
    ),
    path(
        'client/chantiers/<int:pk>/',
        views.client_chantier_detail,
        name='client_chantier_detail'
    ),
]
