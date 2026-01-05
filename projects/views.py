from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Sum, Count, Q
from django.http import JsonResponse
from django.core.paginator import Paginator
from decimal import Decimal
from datetime import timedelta

from users.decorators import only_constructeur, only_client
from .models import Chantier, ChantierPhoto, ChantierNote, ChantierEvenement
from .forms import ChantierForm, ChantierPhotoForm, ChantierNoteForm
from attendance.models import Attendance
from workers.models import Worker


# ============================================================
# DASHBOARD CHANTIER - VUE PRINCIPALE
# ============================================================

@login_required
def chantier_dashboard(request, pk):
    """
    Dashboard complet d'un chantier.
    Accessible au constructeur ET au client concerné.
    """
    chantier = get_object_or_404(Chantier, pk=pk)
    
    # Vérification des droits d'accès
    is_constructeur = request.user == chantier.constructeur
    is_client = request.user == chantier.client
    
    if not (is_constructeur or is_client):
        messages.error(request, "Vous n'avez pas accès à ce chantier.")
        return redirect('dashboard')
    
    # Ouvriers affectés à ce chantier
    ouvriers = chantier.workers.all()
    
    # Statistiques de présence du mois en cours
    today = timezone.now().date()
    debut_mois = today.replace(day=1)
    
    attendances_mois = Attendance.objects.filter(
        chantier=chantier,
        date__gte=debut_mois,
        date__lte=today
    )
    
    stats_presence = {
        'presents': attendances_mois.filter(status='present').count(),
        'absents': attendances_mois.filter(status='absent').count(),
        'retards': attendances_mois.filter(status='retard').count(),
        'demi_journees': attendances_mois.filter(status='demi_journee').count(),
    }
    
    # Calcul des salaires du mois
    salaires_mois = Decimal('0')
    for attendance in attendances_mois:
        salaires_mois += Decimal(str(attendance.salaire_jour))
    
    # Photos récentes (5 dernières)
    photos_recentes = chantier.photos.all()[:5]
    
    # Notes récentes (visibles selon le rôle)
    if is_client:
        notes_recentes = chantier.notes.filter(visible_client=True)[:5]
    else:
        notes_recentes = chantier.notes.all()[:5]
    
    # Timeline des événements
    evenements = chantier.evenements.all()[:10]
    
    # Météo simulée (à remplacer par API réelle si besoin)
    meteo = {
        'temperature': 12,
        'condition': 'Nuageux',
        'icon': 'cloud'
    }
    
    context = {
        'chantier': chantier,
        'ouvriers': ouvriers,
        'stats_presence': stats_presence,
        'salaires_mois': salaires_mois,
        'photos_recentes': photos_recentes,
        'notes_recentes': notes_recentes,
        'evenements': evenements,
        'meteo': meteo,
        'is_constructeur': is_constructeur,
        'is_client': is_client,
        'today': today,
        'debut_mois': debut_mois,
    }
    
    return render(request, 'projects/chantiers/dashboard/main.html', context)


# ============================================================
# GESTION DES PHOTOS
# ============================================================

@login_required
@only_constructeur
def chantier_photos(request, pk):
    """Galerie photos du chantier avec upload."""
    chantier = get_object_or_404(Chantier, pk=pk, constructeur=request.user)
    photos = chantier.photos.all()
    
    # Pagination
    paginator = Paginator(photos, 12)
    page = request.GET.get('page')
    photos_page = paginator.get_page(page)
    
    if request.method == 'POST':
        form = ChantierPhotoForm(request.POST, request.FILES)
        if form.is_valid():
            photo = form.save(commit=False)
            photo.chantier = chantier
            photo.uploaded_by = request.user
            photo.save()
            
            # Créer un événement
            ChantierEvenement.objects.create(
                chantier=chantier,
                type_event='photo',
                description=f"Nouvelle photo ajoutée: {photo.titre or 'Sans titre'}"
            )
            
            messages.success(request, "Photo uploadée avec succès!")
            return redirect('projects:chantier_photos', pk=pk)
    else:
        form = ChantierPhotoForm()
    
    return render(request, 'projects/chantiers/dashboard/photos.html', {
        'chantier': chantier,
        'photos': photos_page,
        'form': form,
    })


@login_required
@only_constructeur
def chantier_photo_delete(request, pk, photo_id):
    """Supprimer une photo."""
    chantier = get_object_or_404(Chantier, pk=pk, constructeur=request.user)
    photo = get_object_or_404(ChantierPhoto, pk=photo_id, chantier=chantier)
    
    if request.method == 'POST':
        photo.delete()
        messages.success(request, "Photo supprimée.")
        return redirect('projects:chantier_photos', pk=pk)
    
    return redirect('projects:chantier_photos', pk=pk)


# ============================================================
# GESTION DE LA PRÉSENCE
# ============================================================

@login_required
@only_constructeur
def chantier_attendance(request, pk):
    """Gestion des présences pour un chantier spécifique."""
    chantier = get_object_or_404(Chantier, pk=pk, constructeur=request.user)
    
    # Date sélectionnée (par défaut aujourd'hui)
    date_str = request.GET.get('date')
    if date_str:
        try:
            selected_date = timezone.datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            selected_date = timezone.now().date()
    else:
        selected_date = timezone.now().date()
    
    # Ouvriers du chantier
    ouvriers = chantier.workers.filter(actif=True)
    
    # Présences existantes pour cette date
    attendances = Attendance.objects.filter(
        chantier=chantier,
        date=selected_date
    ).select_related('worker')
    
    # Créer un dict pour accès rapide
    attendance_dict = {att.worker_id: att for att in attendances}
    
    # Préparer les données pour le template
    ouvriers_data = []
    for ouvrier in ouvriers:
        attendance = attendance_dict.get(ouvrier.id)
        ouvriers_data.append({
            'ouvrier': ouvrier,
            'attendance': attendance,
            'status': attendance.status if attendance else None,
        })
    
    if request.method == 'POST':
        # Traiter le pointage
        for ouvrier in ouvriers:
            status = request.POST.get(f'status_{ouvrier.id}')
            heure_arrivee = request.POST.get(f'arrivee_{ouvrier.id}')
            heure_depart = request.POST.get(f'depart_{ouvrier.id}')
            motif = request.POST.get(f'motif_{ouvrier.id}', '')
            
            if status:
                attendance, created = Attendance.objects.update_or_create(
                    worker=ouvrier,
                    date=selected_date,
                    chantier=chantier,
                    defaults={
                        'status': status,
                        'heure_arrivee': heure_arrivee if heure_arrivee else None,
                        'heure_depart': heure_depart if heure_depart else None,
                        'motif': motif,
                    }
                )
        
        messages.success(request, f"Présences enregistrées pour le {selected_date.strftime('%d/%m/%Y')}.")
        return redirect('projects:chantier_attendance', pk=pk)
    
    # Statistiques du mois
    debut_mois = selected_date.replace(day=1)
    stats_mois = Attendance.objects.filter(
        chantier=chantier,
        date__gte=debut_mois,
        date__lte=selected_date
    ).values('status').annotate(count=Count('id'))
    
    return render(request, 'projects/chantiers/dashboard/attendance.html', {
        'chantier': chantier,
        'ouvriers_data': ouvriers_data,
        'selected_date': selected_date,
        'stats_mois': {s['status']: s['count'] for s in stats_mois},
        'status_choices': Attendance.STATUS_CHOICES,
    })


# ============================================================
# GESTION DES OUVRIERS DU CHANTIER
# ============================================================

@login_required
@only_constructeur
def chantier_workers(request, pk):
    """Gestion des ouvriers affectés au chantier."""
    chantier = get_object_or_404(Chantier, pk=pk, constructeur=request.user)
    
    # Ouvriers du chantier
    ouvriers_chantier = chantier.workers.all()
    
    # Ouvriers disponibles (non affectés)
    ouvriers_disponibles = Worker.objects.filter(
        constructeur=request.user,
        actif=True
    ).exclude(chantiers=chantier)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        worker_id = request.POST.get('worker_id')
        
        if worker_id:
            worker = get_object_or_404(Worker, pk=worker_id, constructeur=request.user)
            
            if action == 'add':
                chantier.workers.add(worker)
                ChantierEvenement.objects.create(
                    chantier=chantier,
                    type_event='ouvrier_affecte',
                    description=f"Ouvrier affecté: {worker.nom_complet}"
                )
                messages.success(request, f"{worker.nom_complet} a été affecté au chantier.")
            
            elif action == 'remove':
                chantier.workers.remove(worker)
                messages.success(request, f"{worker.nom_complet} a été retiré du chantier.")
        
        return redirect('projects:chantier_workers', pk=pk)
    
    return render(request, 'projects/chantiers/dashboard/workers.html', {
        'chantier': chantier,
        'ouvriers_chantier': ouvriers_chantier,
        'ouvriers_disponibles': ouvriers_disponibles,
    })


# ============================================================
# GESTION FINANCIÈRE
# ============================================================

@login_required
def chantier_finances(request, pk):
    """Suivi financier du chantier (salaires, budget)."""
    chantier = get_object_or_404(Chantier, pk=pk)
    
    # Vérification des droits
    is_constructeur = request.user == chantier.constructeur
    is_client = request.user == chantier.client
    
    if not (is_constructeur or is_client):
        messages.error(request, "Accès refusé.")
        return redirect('dashboard')
    
    # Calcul des salaires par ouvrier pour le mois en cours
    today = timezone.now().date()
    debut_mois = today.replace(day=1)
    
    ouvriers_salaires = []
    total_salaires = Decimal('0')
    
    for ouvrier in chantier.workers.all():
        attendances = Attendance.objects.filter(
            worker=ouvrier,
            chantier=chantier,
            date__gte=debut_mois,
            date__lte=today
        )
        
        jours_presents = attendances.filter(status='present').count()
        jours_absents = attendances.filter(status='absent').count()
        jours_retard = attendances.filter(status='retard').count()
        demi_journees = attendances.filter(status='demi_journee').count()
        
        salaire_mois = Decimal('0')
        for att in attendances:
            salaire_mois += Decimal(str(att.salaire_jour))
        
        total_salaires += salaire_mois
        
        ouvriers_salaires.append({
            'ouvrier': ouvrier,
            'jours_presents': jours_presents,
            'jours_absents': jours_absents,
            'jours_retard': jours_retard,
            'demi_journees': demi_journees,
            'salaire_mois': salaire_mois,
        })
    
    # Budget restant
    budget_restant = chantier.budget_prevu - chantier.cout_actuel - total_salaires
    
    context = {
        'chantier': chantier,
        'ouvriers_salaires': ouvriers_salaires,
        'total_salaires': total_salaires,
        'budget_restant': budget_restant,
        'debut_mois': debut_mois,
        'today': today,
        'is_constructeur': is_constructeur,
        'is_client': is_client,
    }
    
    return render(request, 'projects/chantiers/dashboard/finances.html', context)


# ============================================================
# GESTION DES NOTES
# ============================================================

@login_required
@only_constructeur
def chantier_note_add(request, pk):
    """Ajouter une note au chantier."""
    chantier = get_object_or_404(Chantier, pk=pk, constructeur=request.user)
    
    if request.method == 'POST':
        form = ChantierNoteForm(request.POST)
        if form.is_valid():
            note = form.save(commit=False)
            note.chantier = chantier
            note.auteur = request.user
            note.save()
            
            ChantierEvenement.objects.create(
                chantier=chantier,
                type_event='note',
                description=f"Nouvelle note: {note.titre}"
            )
            
            messages.success(request, "Note ajoutée avec succès!")
            return redirect('projects:chantier_dashboard', pk=pk)
    else:
        form = ChantierNoteForm()
    
    return render(request, 'projects/chantiers/dashboard/note_form.html', {
        'chantier': chantier,
        'form': form,
    })


# ============================================================
# VUES CONSTRUCTEUR
# ============================================================

@login_required
@only_constructeur
def chantier_list(request):
    """Liste des chantiers pour le constructeur connecté."""
    chantiers = Chantier.objects.filter(
        constructeur=request.user
    ).order_by('-date_creation')

    return render(
        request,
        'projects/chantiers/constructeur/list.html',
        {'chantiers': chantiers}
    )


@login_required
@only_constructeur
def chantier_detail(request, pk):
    """Détail d'un chantier pour le constructeur."""
    chantier = get_object_or_404(
        Chantier,
        pk=pk,
        constructeur=request.user
    )
    return render(
        request,
        'projects/chantiers/constructeur/detail.html',
        {'chantier': chantier}
    )


@login_required
@only_constructeur
def chantier_add(request):
    """Créer un nouveau chantier."""
    if request.method == 'POST':
        form = ChantierForm(request.POST)
        if form.is_valid():
            chantier = form.save(commit=False)
            chantier.constructeur = request.user  # ✅ Assignation automatique
            chantier.save()
            messages.success(request, f"Le chantier '{chantier.nom}' a été créé avec succès.")
            return redirect('projects:chantier_list')
    else:
        form = ChantierForm()

    return render(
        request,
        'projects/chantiers/constructeur/form.html',
        {'form': form, 'action': 'Créer'}
    )


@login_required
@only_constructeur
def chantier_update(request, pk):
    """Modifier un chantier existant."""
    chantier = get_object_or_404(
        Chantier,
        pk=pk,
        constructeur=request.user
    )

    if request.method == 'POST':
        form = ChantierForm(request.POST, instance=chantier)
        if form.is_valid():
            form.save()
            messages.success(request, f"Le chantier '{chantier.nom}' a été modifié.")
            return redirect('projects:chantier_detail', pk=chantier.pk)
    else:
        form = ChantierForm(instance=chantier)

    return render(
        request,
        'projects/chantiers/constructeur/form.html',
        {
            'form': form,
            'chantier': chantier,
            'action': 'Modifier'
        }
    )


@login_required
@only_constructeur
def chantier_delete(request, pk):
    """Supprimer un chantier."""
    chantier = get_object_or_404(
        Chantier,
        pk=pk,
        constructeur=request.user
    )

    if request.method == 'POST':
        nom = chantier.nom
        chantier.delete()
        messages.success(request, f"Le chantier '{nom}' a été supprimé.")
        return redirect('projects:chantier_list')

    return render(
        request,
        'projects/chantiers/constructeur/confirm_delete.html',
        {'chantier': chantier}
    )


# ============================================================
# VUES CLIENT
# ============================================================

@login_required
@only_client
def client_chantier_list(request):
    """Liste des chantiers pour le client connecté."""
    chantiers = Chantier.objects.filter(
        client=request.user
    ).order_by('-date_creation')

    return render(
        request,
        'projects/chantiers/client/list.html',
        {'chantiers': chantiers}
    )


@login_required
@only_client
def client_chantier_detail(request, pk):
    """Détail d'un chantier pour le client (lecture seule)."""
    chantier = get_object_or_404(
        Chantier,
        pk=pk,
        client=request.user
    )
    return render(
        request,
        'projects/chantiers/client/detail.html',
        {'chantier': chantier}
    )
