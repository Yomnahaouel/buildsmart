from functools import wraps
from django.http import HttpResponseForbidden
from django.shortcuts import redirect


def only_constructeur(view_func):
    """Allow access only to users with role == 'constructor'.

    If the user is not authenticated, the caller should use @login_required
    to enforce authentication. If the user is authenticated but not a
    constructeur, redirect them to the central dashboard.
    """
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return HttpResponseForbidden("Accès refusé")
        if getattr(request.user, 'role', None) != 'constructor':
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)

    return _wrapped


def only_client(view_func):
    """Allow access only to users with role == 'client'."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return HttpResponseForbidden("Accès refusé")
        if getattr(request.user, 'role', None) != 'client':
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)

    return _wrapped
