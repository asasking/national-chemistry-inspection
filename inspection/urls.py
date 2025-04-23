from django.urls import path
from . import views

app_name = 'inspection'

urlpatterns = [
    path('', views.upload_inspection_data, name='upload_inspection_data'),
]