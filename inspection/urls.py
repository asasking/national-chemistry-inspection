from django.urls import path
from . import views

app_name = 'inspection'

urlpatterns = [
    path('', views.upload_inspection_data, name='upload_inspection_data'),
    path('upload-subjects-sessions/', views.upload_subjects_sessions, name='upload_subjects_sessions'),
    path('validate-center/', views.validate_inspection_center, name='validate_inspection_center'),
    path('api/subjects-by-exam-class/', views.get_subjects_by_exam_class, name='subjects_by_exam_class'),
    path('sessions/', views.handle_inspection_session, name='handle_inspection_session'),
    path('inspection/<int:center_id>/print/', views.print_inspection_sheet, name='print_inspection_sheet'),
    path('dashboard/', views.inspection_dashboard, name='dashboard'),
    path('api/dashboard-data/', views.get_dashboard_data, name='get_dashboard_data'),
    path('api/check-subject-sessions/', views.check_subject_sessions, name='check_subject_sessions'),
]
