from django.contrib.auth import authenticate, login, logout
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from .models import User
from users.decorators import only_client, only_constructeur


# ================= HOME =================
def home(request):
    return render(request, 'users/home.html')


@login_required
def dashboard(request):
    """Redirect user to the appropriate dashboard based on role."""
    role = getattr(request.user, 'role', None)
    if role == 'constructor':
        return redirect('constructeur_dashboard')
    elif role == 'client':
        return redirect('client_dashboard')
    return redirect('home')


# ================= REGISTER =================
def register_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        role = request.POST.get('role')
        password = request.POST.get('password')

        if User.objects.filter(username=username).exists():
            messages.error(request, "Username existe déjà")
            return redirect('register')

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        user.role = role
        user.save()

        # Auto-login after registration and redirect to appropriate dashboard
        login(request, user)
        return redirect('dashboard')

    return render(request, 'users/register.html')


# ================= LOGIN =================
def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)

            return redirect('dashboard')

        messages.error(request, "Username ou mot de passe incorrect")

    return render(request, 'users/login.html')


# ================= LOGOUT =================
def logout_view(request):
    logout(request)
    return redirect('homepage:landing')


# ================= DASHBOARDS =================

@login_required
@only_constructeur
def constructeur_dashboard(request):
    """Constructeur dashboard: only accessible to users with role 'constructor'."""
    from projects.models import Chantier
    from django.db.models import Sum
    
    # Récupérer les ouvriers du constructeur
    workers = request.user.workers.all()
    
    # Récupérer les chantiers du constructeur
    chantiers = Chantier.objects.filter(constructeur=request.user).order_by('-date_creation')
    
    # Calculer les statistiques
    stats = {
        'chantiers_actifs': chantiers.filter(statut='en_cours').count(),
        'chantiers_termines': chantiers.filter(statut='termine').count(),
        'total_ouvriers': workers.count(),
        'budget_total': chantiers.aggregate(total=Sum('budget_prevu'))['total'] or 0,
    }
    
    return render(request, 'users/constructeur_dashboard.html', {
        'workers': workers,
        'chantiers': chantiers,
        'stats': stats,
    })


@login_required
@only_client
def client_dashboard(request):
    """Client dashboard: only accessible to users with role 'client'."""
    from projects.models import Chantier
    
    # Récupérer les chantiers du client
    chantiers = Chantier.objects.filter(client=request.user).order_by('-date_creation')
    
    # Calculer les statistiques
    stats = {
        'total_chantiers': chantiers.count(),
        'en_cours': chantiers.filter(statut='en_cours').count(),
        'termines': chantiers.filter(statut='termine').count(),
        'planifies': chantiers.filter(statut='planifie').count(),
    }
    
    return render(request, 'users/client_dashboard.html', {
        'chantiers': chantiers,
        'stats': stats,
    })
