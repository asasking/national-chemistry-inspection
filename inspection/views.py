from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.urls import reverse
from django.http import HttpResponse, HttpResponseRedirect
import csv
from django.views.decorators.http import require_http_methods
from .models import InspectionCenter, InspectionRoom, Session, InspectionSession
from core.models import Subject, ExamClass


from .forms import InspectionSessionFormSet

@require_http_methods(['GET', 'POST'])
def upload_inspection_data(request):
    if request.method == 'POST':
        if 'file' not in request.FILES:
            messages.error(request, 'No file provided')
            return HttpResponseRedirect(reverse('inspection:upload_inspection_data'))

        file = request.FILES['file']
        if not file.name.endswith('.csv'):
            messages.error(request, 'Only CSV files are allowed')
            return HttpResponseRedirect(reverse('inspection:upload_inspection_data'))

        try:
            reader = csv.DictReader(file.read().decode('utf-8').splitlines())
            created_centers = 0
            created_rooms = 0
            errors = []

            for row in reader:
                center_name = row.get('center_name')
                center_location = row.get('center_location')
                room_name = row.get('room_name')

                if not all([center_name, center_location, room_name]):
                    errors.append(f"Missing required fields in row: {row}")
                    continue

                try:
                    # Create or get the inspection center
                    center, center_created = InspectionCenter.objects.get_or_create(
                        name=center_name,
                        defaults={'location': center_location}
                    )
                    if center_created:
                        created_centers += 1

                    # Create the inspection room
                    room, room_created = InspectionRoom.objects.get_or_create(
                        name=room_name,
                        center=center
                    )
                    if room_created:
                        created_rooms += 1

                except Exception as e:
                    errors.append(f"Error processing row {row}: {str(e)}")

            if errors:
                messages.warning(request, f'Upload completed with {len(errors)} errors')
            messages.success(
                request,
                f'Successfully created {created_centers} centers and {created_rooms} rooms'
            )
            return HttpResponseRedirect(reverse('inspection:upload_inspection_data'))

        except Exception as e:
            messages.error(request, f'Error processing file: {str(e)}')
            return HttpResponseRedirect(reverse('inspection:upload_inspection_data'))

    # GET request - display the upload form
    context = {
        'title': 'Upload Inspection Data',
        'centers_count': InspectionCenter.objects.count(),
        'rooms_count': InspectionRoom.objects.count()
    }
    return render(request, 'upload_inspection_data.html', context)


@require_http_methods(['GET', 'POST'])
def upload_subjects_sessions(request):
    if request.method == 'POST':
        if 'file' not in request.FILES:
            messages.error(request, 'No file provided')
            return HttpResponseRedirect(reverse('inspection:upload_subjects_sessions'))

        file = request.FILES['file']
        if not file.name.endswith('.csv'):
            messages.error(request, 'Only CSV files are allowed')
            return HttpResponseRedirect(reverse('inspection:upload_subjects_sessions'))

        try:
            reader = csv.DictReader(file.read().decode('utf-8').splitlines())
            created_subjects = 0
            created_sessions = 0
            errors = []

            for row in reader:
                subject_name = row.get('subject_name')
                subject_code = row.get('subject_code')
                session_name = row.get('session_name')

                if not all([subject_name, subject_code, session_name]):
                    errors.append(f"Missing required fields in row: {row}")
                    continue

                try:
                    # Create or get the subject
                    subject, subject_created = Subject.objects.get_or_create(
                        code=subject_code,
                        defaults={'name': subject_name}
                    )
                    if subject_created:
                        created_subjects += 1

                    # Create the session
                    session, session_created = Session.objects.get_or_create(
                        subject=subject,
                        name=session_name
                    )
                    if session_created:
                        created_sessions += 1

                except Exception as e:
                    errors.append(f"Error processing row {row}: {str(e)}")

            if errors:
                messages.warning(request, f'Upload completed with {len(errors)} errors')
            messages.success(
                request,
                f'Successfully created {created_subjects} subjects and {created_sessions} sessions'
            )
            return HttpResponseRedirect(reverse('inspection:upload_subjects_sessions'))

        except Exception as e:
            messages.error(request, f'Error processing file: {str(e)}')
            return HttpResponseRedirect(reverse('inspection:upload_subjects_sessions'))

    # GET request - display the upload form
    context = {
        'title': 'Upload Subjects and Sessions',
        'subjects_count': Subject.objects.count(),
        'sessions_count': Session.objects.count()
    }
    return render(request, 'inspection/upload_subjects_sessions.html', context)






'''almost the inspection views starts here'''

@require_http_methods(['GET', 'POST'])
def validate_inspection_center(request):
    if request.method == 'POST':
        # Get form data
        center_name = request.POST.get('center_name')
        exam_year = request.POST.get('exam_year')
        exam_class_id = request.POST.get('exam_class')
        subject_id = request.POST.get('subject')

        try:
            # Convert to proper types
            exam_year = int(exam_year)
            exam_class_id = int(exam_class_id)
            subject_id = int(subject_id)

            # Try to get the inspection center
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
                # Redirect to the inspection session handling view
                return redirect(reverse('inspection:handle_inspection_session'))


            if not inspection_center:
                messages.error(
                    request, 
                    'No inspection center found with these details. Please verify your information.'
                )
                return render(request, 'validate_inspection_center.html', {
                    'exam_classes': ExamClass.objects.all(),
                    'error': True
                })

            # Redirect to the inspection session handling page
        except ValueError:
            messages.error(request, 'Invalid data provided. Please check your inputs.')
            return render(request, 'validate_inspection_center.html', {
                'exam_classes': ExamClass.objects.all(),
                'error': True
            })
        
        except Exception as e:
            messages.error(request, f'An error occurred: {str(e)}')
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



from django.http import JsonResponse
# from django.db.models import Distinct not needded for now
from core.models import CenterRegistration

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







def handle_inspection_session(request):
    inspection_center_id = request.session.get('validated_inspection_center_id')
    if not inspection_center_id:
        messages.error(request, 'Invalid session. Please validate the inspection center again.')
        return redirect(reverse('inspection:validate_inspection_center'))

    inspection_center = get_object_or_404(InspectionCenter, id=inspection_center_id)

    if request.method == 'POST':
        formset = InspectionSessionFormSet(request.POST)
        if formset.is_valid():
            for form in formset:
                if form.is_valid() and form.has_changed():
                    inspection_session = form.save(commit=False)
                    inspection_session.exam_year = inspection_center.exam_year
                    inspection_session.exam_class = inspection_center.exam_class
                    inspection_session.subject = inspection_center.subject
                    # Now save the inspection session
                    inspection_session.save()
            messages.success(request, 'Inspection sessions submitted successfully.')
            del request.session['validated_inspection_center_id']
            return redirect('inspection:handle_inspection_session')   # later if there will be necessity of redirecting to another view it will be redirected here
        else:
            messages.error(request, 'There were errors in the submitted data.')
    else:
        formset = InspectionSessionFormSet(
            queryset=InspectionSession.objects.none(),
            form_kwargs={'inspection_center': inspection_center}
        )

    context = {
        'inspection_center': inspection_center,
        'formset': formset,
    }
    return render(request, 'inspection_session_sheet.html', context)



# # the following code is an altenative api view to fetch distinct subjects by exam class and year
# altenative api view to fetch distinct subjects by exam class and year
# database does not suppport distinct featuture of fetching unique subjects by id

# def get_subjects_by_exam_class(request):
#     exam_class_id = request.GET.get('exam_class_id')
#     exam_year = request.GET.get('exam_year', 2025)

#     if not exam_class_id:
#         return JsonResponse({'error': 'Exam class ID is required'}, status=400)

#     try:
#         # Get unique subjects using values() and distinct() on subject fields only
#         subjects = CenterRegistration.objects.filter(
#             exam_class_id=exam_class_id,
#             exam_year=exam_year
#         ).values(
#             'subject_id',
#             'subject__name',
#             'subject__code'
#         ).distinct('subject_id')  # This ensures we get unique subjects only

#         # Alternative approach if your database doesn't support distinct on specific fields
#         seen_subjects = set()
#         unique_subjects = []
        
#         for subject in subjects:
#             subject_id = subject['subject_id']
#             if subject_id not in seen_subjects:
#                 seen_subjects.add(subject_id)
#                 unique_subjects.append({
#                     'id': subject_id,
#                     'name': subject['subject__name'],
#                     'code': subject['subject__code']
#                 })

#         return JsonResponse({'subjects': unique_subjects})
#     except Exception as e:
#         return JsonResponse({'error': str(e)}, status=400)