from django.urls import path, reverse_lazy
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
	path('register/', views.register_view, name='register'),
	path('login/', auth_views.LoginView.as_view(template_name='users/login.html'), name='login'),
	path('logout/', views.logout_view, name='logout'),
	path('home/', views.home, name='home'),

	# central dashboard route redirects based on role
	path('dashboard/', views.dashboard, name='dashboard'),
	path('dashboard/constructeur/', views.constructeur_dashboard, name='constructeur_dashboard'),
	path('dashboard/client/', views.client_dashboard, name='client_dashboard'),
]

