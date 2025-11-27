from django.urls import path
from . import views

app_name = 'pairing'

urlpatterns = [
    path('validate/', views.validate_pairing, name='validate_pairing'),
    path('sessions/', views.handle_pairing, name='handle_pairing'),
    path('api/subjects-by-exam-class/', views.get_subjects_by_exam_class, name='subjects_by_exam_class'),
    path('api/create-envelopes/', views.create_envelopes, name='create_envelopes'),
]
