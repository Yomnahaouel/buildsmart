from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Worker
from .forms import WorkerForm
from users.decorators import only_constructeur


@login_required
@only_constructeur
def worker_list(request):
    workers = Worker.objects.filter(constructeur=request.user).order_by('nom')
    stats = {
        'total': workers.count(),
        'actifs': workers.filter(actif=True).count(),
        'inactifs': workers.filter(actif=False).count(),
    }
    return render(request, 'workers/worker_list.html', {'workers': workers, 'stats': stats})


@login_required
@only_constructeur
def add_worker(request):
    if request.method == 'POST':
        form = WorkerForm(request.POST, user=request.user)
        if form.is_valid():
            worker = form.save(commit=False)
            worker.constructeur = request.user
            worker.save()
            form.save_m2m()  # Sauvegarder les relations ManyToMany (chantiers)
            messages.success(request, f"L'ouvrier '{worker.nom_complet}' a été ajouté avec succès.")
            return redirect('workers:worker_list')
    else:
        form = WorkerForm(user=request.user)

    return render(request, 'workers/add_worker.html', {'form': form})


@login_required
@only_constructeur
def edit_worker(request, pk):
    """Edit an existing worker belonging to the logged-in constructeur."""
    worker = get_object_or_404(Worker, pk=pk, constructeur=request.user)
    if request.method == 'POST':
        form = WorkerForm(request.POST, instance=worker, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, f"L'ouvrier '{worker.nom_complet}' a été modifié.")
            return redirect('workers:worker_list')
    else:
        form = WorkerForm(instance=worker, user=request.user)

    return render(request, 'workers/add_worker.html', {'form': form, 'editing': True, 'worker': worker})


@login_required
@only_constructeur
def delete_worker(request, pk):
    worker = get_object_or_404(Worker, pk=pk, constructeur=request.user)
    if request.method == 'POST':
        nom = worker.nom_complet
        worker.delete()
        messages.success(request, f"L'ouvrier '{nom}' a été supprimé.")
        return redirect('workers:worker_list')
    
    return render(request, 'workers/worker_confirm_delete.html', {'worker': worker})
