from django.urls import path
from . import views

app_name = 'ai_module'

urlpatterns = [
    # API Endpoints
    path('api/estimate/', views.api_estimate, name='api_estimate'),
    path('api/recommend/', views.api_recommend_constructors, name='api_recommend'),
    path('api/status/', views.api_model_status, name='api_status'),
    path('api/train/', views.api_train_model, name='api_train'),
    
    # Dashboard admin
    path('dashboard/', views.dashboard_ai, name='dashboard'),
]
