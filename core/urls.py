from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('', views.upload_centers_csv, name='upload_centers'),
]