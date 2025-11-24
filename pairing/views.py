from django.shortcuts import render, redirect
from . models import PairingSession
from django.views.decorators.http import require_http_methods
from  core.models import CenterRegistration, ExamClass
from inspection.models import InspectionCenter
from django.contrib import messages
from django.urls import reverse
from django.http import JsonResponse
# Create your views here.

@require_http_methods(['GET', 'POST' ])
def validate_pairing(request):
    if request.method == 'POST':
        center_name=request.POST.get("center_name")
        exam_class_id = request.POST.get("exam_class")
        exam_year = request.POST.get("exam_year")
        subject_id = request.POST.get("subject")

        try:
            exam_class_id=int(exam_class_id)
            exam_year = int(exam_year)
            subject_id = int(subject_id)

            # access the inspection center
            inspection_center = InspectionCenter.objects.filter(
                name=center_name,
                exam_year=exam_year,
                exam_class_id=exam_class_id,
                subject_id=subject_id
            ).first()

            if inspection_center:

                request.session['validated_inspection_center_id'] = inspection_center.id
                messages.success(
                    request,
                    f'Details verified. Redirecting to the inspection session handling.'
                )
                # Redirect to the pairing session handling view, to be replaced

                return redirect(reverse('inspection:handle_inspection_session'))
            
            if not inspection_center:
                messages.error(
                    request, 
                    'No inspection center found with these details. Please verify your information.'
                )
                # the template is to be created here for the pairing verification
                return render(request, 'validate_inspection_center.html', {
                    'exam_classes': ExamClass.objects.all(),
                    'error': True
                })
        except ValueError:
            messages.error(request, 'Invalid data provided. Please check your inputs.')

            # back to the  pairing verification
            return render(request, 'validate_inspection_center.html', {
                'exam_classes': ExamClass.objects.all(),
                'error': True
            })
        
        except Exception as e:
            messages.error(request, f'An error occurred: {str(e)}')
            # pairing to be rendered here
            return render(request, 'validate_inspection_center.html', {
                'exam_classes': ExamClass.objects.all(),
                'error': True
            })

    # GET request - show the form
    context = {
        'exam_classes': ExamClass.objects.all(),
        'current_year': 2025  # You might want to make this dynamic
    }
    return render(request, 'validate_inspection_center.html', context)


def get_subjects_by_exam_class(request):
    exam_class_id = request.GET.get('exam_class_id')
    exam_year = request.GET.get('exam_year', 2025)

    if not exam_class_id:
        return JsonResponse({'error': 'Exam class ID is required'}, status=400)

    try:
        # Get unique subjects that have registrations for this exam class and year
        subjects = CenterRegistration.objects.filter(
            exam_class_id=exam_class_id,
            exam_year=exam_year
        ).values(
            'subject_id',
            'subject__name',
            'subject__code'
        ).distinct()  # This ensures we get unique subjects only

        subject_list = [
            {
                'id': subject['subject_id'],
                'name': subject['subject__name'],
                'code': subject['subject__code']
            }
            for subject in subjects
        ]

        return JsonResponse({'subjects': subject_list})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)



# here the pairing sheet is to be placed its backend
def handle_pairing(request):
    registrations = CenterRegistration.objects.filter(

    )

