from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('upload_centers/', views.upload_centers_csv, name='upload_centers'),
    path('', views.home, name='homepage'),
]