from django.shortcuts import render, redirect
from . models import PairingSession
from django.views.decorators.http import require_http_methods
from core.models import CenterRegistration, ExamClass
from core.validators import validate_inspection_center_details, get_subjects_by_exam_class_data
from inspection.models import InspectionCenter
from django.contrib import messages
from django.urls import reverse
from django.http import JsonResponse
# Create your views here.

@require_http_methods(['GET', 'POST'])
def validate_pairing(request):
    """
    Validates pairing center details using shared validation logic.
    Reuses the same template as inspection validation.
    """
    if request.method == 'POST':
        center_name = request.POST.get("center_name")
        exam_class_id = request.POST.get("exam_class")
        exam_year = request.POST.get("exam_year")
        subject_id = request.POST.get("subject")

        try:
            # Use centralized validator (same as inspection)
            inspection_center = validate_inspection_center_details(
                center_name, exam_year, exam_class_id, subject_id
            )
            
            request.session['validated_inspection_center_id'] = inspection_center.id
            messages.success(
                request,
                f'Details verified. Redirecting to the pairing session handling.'
            )
            # Redirect to the pairing session handling view (placeholder for now)
            return redirect(reverse('pairing:handle_pairing'))
        
        except ValueError as e:
            messages.error(request, str(e))
            return render(request, 'validate_inspection_center.html', {
                'exam_classes': ExamClass.objects.all(),
                'error': True,
                'flow_type': 'pairing'
            })
        
        except Exception as e:
            messages.error(request, f'An error occurred: {str(e)}')
            return render(request, 'validate_inspection_center.html', {
                'exam_classes': ExamClass.objects.all(),
                'error': True,
                'flow_type': 'pairing'
            })

    # GET request - show the form
    context = {
        'exam_classes': ExamClass.objects.all(),
        'current_year': 2025,
        'flow_type': 'pairing'
    }
    return render(request, 'validate_inspection_center.html', context)


def get_subjects_by_exam_class(request):
    """
    Fetches subjects by exam class (shared with inspection app).
    """
    exam_class_id = request.GET.get('exam_class_id')
    exam_year = request.GET.get('exam_year', 2025)

    try:
        # Use centralized validator
        subject_list = get_subjects_by_exam_class_data(exam_class_id, exam_year)
        return JsonResponse({'subjects': subject_list})
    except ValueError as e:
        return JsonResponse({'error': str(e)}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


# Placeholder for pairing session handling
def handle_pairing(request):
    """
    Placeholder for pairing session handling.
    Will be implemented to mirror inspection:handle_inspection_session.
    """
    inspection_center_id = request.session.get('validated_inspection_center_id')
    if not inspection_center_id:
        messages.error(request, 'Your session for submitting data has either expired or was not started.')
        return redirect(reverse('pairing:validate_pairing'))
    
    # TODO: Implement pairing session handling similar to inspection:handle_inspection_session
    # This should create/manage PairingSession records
    
    return render(request, 'pairing_session_sheet.html', {
        'message': 'Pairing session handling - to be implemented'
    })


