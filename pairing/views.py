from django.shortcuts import render
from . models import PairingSession
from django.views.decorators.http import require_http_methods
from  core.models import CenterRegistration
# Create your views here.

@require_http_methods(['GET', 'POST'])
def validate_pairing(request):
    if request.method == 'POST':
        center_name=request.POST.get("center_name")
        exam_class = request.POST.get("exam_class")
        exam_year = request.POST.get("exam_year")
        subject = request.POST.get("subject")

def handle_pairing(request):
    registrations = CenterRegistration.objects.filter(

    )

