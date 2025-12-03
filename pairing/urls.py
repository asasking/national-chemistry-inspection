from django.urls import path
from . import views

app_name = 'pairing'

urlpatterns = [
    path('validate/', views.validate_pairing, name='validate_pairing'),
    path('sessions/', views.handle_pairing, name='handle_pairing'),
    path('print/<int:inspection_center_id>/', views.print_pairing_sheet, name='print_pairing_sheet'),
    path('api/subjects-by-exam-class/', views.get_subjects_by_exam_class, name='subjects_by_exam_class'),
    path('api/inspection-rooms/', views.get_inspection_rooms, name='inspection_rooms'),
    path('api/create-envelopes/', views.create_envelopes, name='create_envelopes'),
    path('api/get-existing-session/', views.get_existing_pairing_session, name='get_existing_pairing_session'),
    path('api/create_or_update_pairing/', views.create_or_update_pairing_session, name='create_or_update_pairing_session'),
    
]
