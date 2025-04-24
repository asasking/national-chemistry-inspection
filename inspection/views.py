from django.shortcuts import render
from django.contrib import messages
from django.urls import reverse
from django.http import HttpResponseRedirect
import csv
from django.views.decorators.http import require_http_methods
from .models import InspectionCenter, InspectionRoom, Session
from core.models import Subject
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

