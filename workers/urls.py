from django.urls import path
from . import views

app_name = 'workers'

urlpatterns = [
    path('', views.worker_list, name='worker_list'),
    path('add/', views.add_worker, name='add_worker'),
    path('edit/<int:pk>/', views.edit_worker, name='edit_worker'),
    path('delete/<int:pk>/', views.delete_worker, name='delete_worker'),
]
