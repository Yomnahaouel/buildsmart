from django.urls import path
from . import views

urlpatterns = [
    path('daily/', views.today_attendance, name='attendance_daily_board'),
    path('add/', views.today_attendance, name='attendance_add'),  # POST to same view
    path('', views.today_attendance, name='attendance_list'),
]
