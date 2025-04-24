from django.urls import path
from . import views

app_name = 'inspection'

urlpatterns = [
    path('', views.upload_inspection_data, name='upload_inspection_data'),
    path('upload-subjects-sessions/', views.upload_subjects_sessions, name='upload_subjects_sessions'),
    path('validate-center/', views.validate_inspection_center, name='validate_inspection_center'),
]