
from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),

    path('register/', views.register_patient, name='register_patient'),

    path('dashboard/', views.dashboard, name='dashboard'),

    path(
        'update-status/<int:patient_id>/',
        views.update_patient_status,
        name='update_patient_status'
    ),

    path('track/', views.track_patient, name='track_patient'),

    path('call-next/', views.call_next_patient, name='call_next_patient'),

    path('queue-display/', views.queue_display, name='queue_display'),
]
