from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.urls import reverse
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
import csv
from django.views.decorators.http import require_http_methods
from .models import InspectionCenter, InspectionRoom, Session, InspectionSession, InspectionRoomSummaries, InspectionCenterSummaries
from core.models import Subject, ExamClass, CenterRegistration, Center
from django.db.models import F, CharField, Value, Count, Sum, Q
from django.db.models.functions import Concat

from .forms import InspectionSessionFormSet
from django.db import IntegrityError
from django.views.generic import TemplateView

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
                exam_class = row.get('exam_class')
                exam_year = row.get('exam_year')
                subject = row.get('subject')
                room_name = row.get('room_name')

                if not all([center_name, center_location,exam_class,  room_name]):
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
        messages.error(request, 'Your session for submitting data has either expired or was not started.')
        return redirect(reverse('inspection:validate_inspection_center'))

    inspection_center = get_object_or_404(InspectionCenter, id=inspection_center_id)
    
    # Check if subject has sessions
    has_sessions = Session.objects.filter(subject=inspection_center.subject).exists()
    sessions = Session.objects.filter(subject=inspection_center.subject) if has_sessions else None

    # Get center registrations
    center_registrations = CenterRegistration.objects.filter(
        exam_class=inspection_center.exam_class,
        subject=inspection_center.subject,
        exam_year=inspection_center.exam_year
    ).select_related('center').order_by('center__Center_number', 'center__name')

    if not center_registrations.exists():
        messages.error(request, 'No registered centers found for this exam class and subject.')
        return redirect(reverse('inspection:validate_inspection_center'))

    if request.method == 'POST':
        formset = InspectionSessionFormSet(request.POST, form_kwargs={
            'inspection_center': inspection_center
        })
        if formset.is_valid():
            sessions_saved = 0
            sessions_skipped = 0

            # added by gemini to check for integrity

            sessions_errored = 0
            error_messages = []
            
            for form in formset:
                if form.is_valid():

                    # Check if all required fields for a complete session are filled
                    required_fields = [
                        form.cleaned_data.get('inspection_room'),
                        form.cleaned_data.get('present') is not None,
                        form.cleaned_data.get('absent') is not None,
                        form.cleaned_data.get('scripts_counted') is not None,
                        form.cleaned_data.get('inspector_initials')
                    ]
                    
                    # Only save if all required fields are filled
                    if all(required_fields):
                        inspection_session = form.save(commit=False)
                        inspection_session.exam_year = inspection_center.exam_year
                        inspection_session.exam_class = inspection_center.exam_class
                        inspection_session.subject = inspection_center.subject
                        # Ensure subject_session is saved from the form data
                        if form.cleaned_data.get('subject_session'):
                            inspection_session.subject_session = form.cleaned_data['subject_session']
                        
                        # catching integrityerors
                        try:
                            inspection_session.save()
                            sessions_saved += 1

                        except IntegrityError as e:
                            sessions_errored += 1
                            error_detail = 'An inspectionsession sesion for the given subject/subjectsession at the given center is already filled.'
                            if 'unique_inspection_no_session' in str(e):
                                error_detail += " (Same center, subject, year, and class)."
                            elif 'unique_inspection_with_session' in str(e):
                                error_detail += " (Same center, subject, session, year, and class)."
                            error_messages.append(f"Center: {inspection_session.exam_center.name}, Room: {inspection_session.inspection_room.name if inspection_session.inspection_room else 'N/A'}, Subject Session: {inspection_session.subject_session.name if inspection_session.subject_session else 'N/A'} ({inspection_session.subject_session.code if inspection_session.subject_session else 'N/A'}) - {error_detail}")   
                    
                    else:       
                        sessions_skipped += 1

            if sessions_saved > 0 or sessions_errored > 0:
                success_message = f'Successfully saved {sessions_saved} inspection sessions.'
                if sessions_skipped > 0:
                    success_message += f' {sessions_skipped} incomplete sessions were skipped.'
                if sessions_errored > 0:
                    error_message = f' {sessions_errored} existing inspection sessions were not saved.'
                    if error_messages:
                        error_message += " Details: " + ", ".join(error_messages)
                    messages.warning(request, error_message)
                messages.success(request, success_message)
                del request.session['validated_inspection_center_id']
                return redirect('inspection:handle_inspection_session')
            else:
                messages.warning(
                    request,
                    'No sessions were saved. Please fill in all required fields for at least one session.'
                )
        else:
            messages.error(request, 'There were errors in the submitted data.')

    else:
        inspection_room = inspection_center.inspectionroom_set.first()
        initial_data = []

        if not has_sessions:
            # Handle standalone subjects
            for reg in center_registrations:
                initial_data.append({
                    'exam_center': reg.center,
                    'inspection_room': inspection_room.id if inspection_room else None,
                    'scripts_counted': 0,
                    'present': 0,
                    'absent': 0,
                    'isal_present': False,
                    'sitting_plan_present': False,
                    'certificate_of_invigilation_present': False,
                })
        else:
            # Handle subjects with sessions
            for reg in center_registrations:
                for session in sessions:
                    initial_data.append({
                        'exam_center': reg.center,
                        'inspection_room': inspection_room.id if inspection_room else None,
                        'subject_session': session.id,
                        'scripts_counted': 0,
                        'present': 0,
                        'absent': 0,
                        'isal_present': False,
                        'sitting_plan_present': False,
                        'certificate_of_invigilation_present': False,
                    })

        # Create formset with initial data
        formset = InspectionSessionFormSet(
            queryset=InspectionSession.objects.none(),
            initial=initial_data,
            form_kwargs={'inspection_center': inspection_center}
        )
        
        formset.extra = len(initial_data)
        formset.min_num = len(initial_data)
        formset.max_num = len(initial_data)

    # Group forms by center for session-based subjects
    if has_sessions:
        center_groups = {}
        for form in formset:
            center = form.initial.get('exam_center')
            if center:
                if center not in center_groups:
                    center_groups[center] = []
                center_groups[center].append(form)
        formset.center_groups = center_groups

    context = {
        'inspection_center': inspection_center,
        'formset': formset,
        'center_registrations': center_registrations,
        'has_sessions': has_sessions,
        'sessions': sessions,
    }
    # Add validation requirements to context
    context.update({
        'required_fields': [
            'inspection_room',
            'present',
            'absent',
            'scripts_counted',
            'inspector_initials'
        ]
    })
    
    return render(request, 'inspection_session_sheet.html', context)


def print_inspection_sheet(request, center_id):
    inspection_center = get_object_or_404(InspectionCenter, id=center_id)
    
    # Get all exam centers registered for this subject and exam class
    exam_centers = Center.objects.filter(
        registrations__subject=inspection_center.subject,
        registrations__exam_class=inspection_center.exam_class,
        registrations__exam_year=inspection_center.exam_year
    ).distinct().order_by('Center_number', 'name' )

    # Check if subject has sessions
    subject_sessions = Session.objects.filter(subject=inspection_center.subject)
    has_sessions = subject_sessions.exists()

    context = {
        'inspection_center': inspection_center,
        'exam_centers': exam_centers,
        'has_sessions': has_sessions,
        'subject_sessions': subject_sessions if has_sessions else None,
    }
    
    return render(request, 'print_inspection_sheet.html', context)


def inspection_dashboard(request):
    context = {
        'exam_years': CenterRegistration.objects.values_list('exam_year', flat=True).distinct(),
        'exam_classes': ExamClass.objects.all(),
        'total_envelopes': InspectionSession.objects.count(),
        'total_scripts': InspectionSession.objects.aggregate(total=Sum('scripts_counted'))['total'] or 0,
        'deviating_sessions': InspectionSession.objects.filter(
            scripts_counted__gt=F('exam_center__registrations__registered_candidates')
        ).count()
    }
    return render(request, 'inspection_dashboard.html', context)


def get_dashboard_data(request):
    exam_year = request.GET.get('exam_year')
    exam_class = request.GET.get('exam_class')
    subject = request.GET.get('subject')
    session = request.GET.get('session')

    # Base queryset for center registrations
    registrations = CenterRegistration.objects.all()
    
    # Apply filters
    if exam_year:
        registrations = registrations.filter(exam_year=exam_year)
    if exam_class:
        registrations = registrations.filter(exam_class_id=exam_class)
    if subject:
        registrations = registrations.filter(subject_id=subject)

    # Get inspection sessions
    sessions_data = []
    for reg in registrations:
        sessions_query = InspectionSession.objects.filter(
            exam_center=reg.center,
            subject=reg.subject,
            exam_year=reg.exam_year
        )
        
        if session:
            sessions_query = sessions_query.filter(subject_session_id=session)

        sessions = sessions_query.values(
            'inspection_room__name',
            'scripts_counted',
            'present',
            'absent',
            'subject_session__name'
        )

        center_data = {
            'center_name': reg.center.name,
            'center_number': reg.center.Center_number,
            'registered_candidates': reg.registered_candidates,
            'sessions': list(sessions),
            'has_deviations': any(
                s['scripts_counted'] != reg.registered_candidates 
                for s in sessions
            )
        }
        sessions_data.append(center_data)

    # Calculate summary data
    summary = {
        'total_envelopes': sum(len(d['sessions']) for d in sessions_data),
        'total_scripts': sum(
            s['scripts_counted'] 
            for d in sessions_data 
            for s in d['sessions']
        ),
        'deviating_sessions': sum(
            1 for d in sessions_data if d['has_deviations']
        )
    }

    return JsonResponse({
        'summary': summary,
        'sessions': sessions_data
    })


def check_subject_sessions(request):
    subject_id = request.GET.get('subject_id')
    if not subject_id:
        return JsonResponse({'error': 'Subject ID required'}, status=400)

    sessions = Session.objects.filter(subject_id=subject_id)
    has_sessions = sessions.exists()

    return JsonResponse({
        'has_sessions': has_sessions,
        'sessions': list(sessions.values('id', 'name', 'code')) if has_sessions else []
    })


class DashboardView(TemplateView):
    template_name = 'dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get filter parameters
        inspection_center_id = self.request.GET.get('inspection_center')
        inspection_room_id = self.request.GET.get('inspection_room')
        exam_year = self.request.GET.get('year')

        # Base queryset for summaries with select_related to avoid N+1 queries
        center_summaries = InspectionCenterSummaries.objects.select_related(
            'inspection_center'
        ).all()
        
        # Apply filters if provided
        if exam_year:
            center_summaries = center_summaries.filter(
                inspection_center__exam_year=exam_year
            )

        # Enhanced overall statistics calculation
        overall_stats = center_summaries.aggregate(
            total_centers=Count('inspection_center', distinct=True),
            total_rooms=Sum('total_inspection_rooms'),
            total_envelopes=Sum('total_envelopes_received'),
            total_scripts=Sum('total_scripts_counted'),
            total_presentees=Sum('total_presentees'),
            total_absentees=Sum('total_absentees'),
            total_missing_docs=Sum('total_document_issues')
        )

        # Add percentage calculations
        if overall_stats['total_presentees'] and overall_stats['total_absentees']:
            total_candidates = overall_stats['total_presentees'] + overall_stats['total_absentees']
            overall_stats['attendance_rate'] = (overall_stats['total_presentees'] / total_candidates) * 100
        else:
            overall_stats['attendance_rate'] = 0

        context['overall_stats'] = overall_stats
        
        if inspection_center_id:
            inspection_center = get_object_or_404(
                InspectionCenter.objects.select_related('exam_class', 'subject'),
                id=inspection_center_id
            )
            
            context['selected_center'] = inspection_center
            
            # Get center summary data
            center_summary = InspectionCenterSummaries.objects.filter(
                inspection_center=inspection_center
            ).first()

            if center_summary:
                # Get room-specific summaries if room filter is applied
                if inspection_room_id:
                    room_summaries = InspectionRoomSummaries.objects.filter(
                        inspection_room_id=inspection_room_id
                    ).first()
                    
                    if room_summaries:
                        # Update theory session summaries for the specific room
                        center_summary.theory_session_summaries = room_summaries.theory_session_summaries
                        center_summary.total_practical_scripts_counted = room_summaries.total_practical_scripts_counted
                        center_summary.total_scripts_counted = room_summaries.total_scripts_counted
                        center_summary.total_document_issues = room_summaries.total_missing_documents
                        center_summary.total_inspection_rooms = 1  # Since we're filtering by one room

            context['center_summary'] = center_summary
            
            # Existing session handling code
            has_sessions = Session.objects.filter(
                subject=inspection_center.subject
            ).exists()
            context['is_session_based'] = has_sessions
            
            registrations = CenterRegistration.objects.select_related(
                'center', 'subject'
            ).filter(
                exam_class=inspection_center.exam_class,
                subject=inspection_center.subject,
                exam_year=inspection_center.exam_year
            )

            if has_sessions:
                sessions = Session.objects.filter(
                    subject=inspection_center.subject
                )
                inspection_data = []
                
                for reg in registrations:
                    session_data = []
                    has_inspected_session = False
                    
                    for session in sessions:
                        inspection_query = InspectionSession.objects.filter(
                            exam_center=reg.center,
                            subject=reg.subject,
                            subject_session=session,
                            exam_year=inspection_center.exam_year
                        ).select_related('inspection_room')

                        # Apply room filter if specified
                        if inspection_room_id:
                            inspection_query = inspection_query.filter(
                                inspection_room_id=inspection_room_id
                            )

                        inspection_session = inspection_query.first()
                        
                        if inspection_session:
                            has_inspected_session = True
                            session_data.append({
                                'session': session,
                                'inspection': inspection_session
                            })
                        elif not inspection_room_id:
                            # Only add non-inspected sessions when not filtering by room
                            session_data.append({
                                'session': session,
                                'inspection': None
                            })
                    
                    # Add registration data only if it has relevant inspected sessions
                    if has_inspected_session:
                        inspection_data.append({
                            'registration': reg,
                            'sessions': session_data
                        })
            else:
                # Handle stand-alone subjects
                inspection_query = InspectionSession.objects.filter(
                    exam_center__in=registrations.values('center'),
                    subject=inspection_center.subject,
                    exam_year=inspection_center.exam_year
                ).select_related('inspection_room')

                if inspection_room_id:
                    inspection_query = inspection_query.filter(
                        inspection_room_id=inspection_room_id
                    )

                inspection_data = []
                for reg in registrations:
                    inspection_session = inspection_query.filter(
                        exam_center=reg.center
                    ).first()
                    
                    if inspection_session:
                        inspection_data.append({
                            'registration': reg,
                            'inspection': inspection_session
                        })

            context['inspection_data'] = inspection_data

            # Add attendance data to center summary context
            if center_summary:
                context.update({
                    'attendance_data': {
                        'total_present': center_summary.total_presentees,
                        'total_absent': center_summary.total_absentees,
                        'attendance_rate': (
                            (center_summary.total_presentees / 
                             (center_summary.total_presentees + center_summary.total_absentees)) * 100
                            if (center_summary.total_presentees + center_summary.total_absentees) > 0 
                            else 0
                        )
                    }
                })

        # Optimize filter options queries
        context['inspection_centers'] = InspectionCenter.objects.select_related(
            'exam_class', 'subject'
        ).all()
        
        context['exam_years'] = InspectionCenter.objects.values_list(
            'exam_year', flat=True
        ).distinct().order_by('-exam_year')
        
        # Preserve selected values
        context['selected_filters'] = {
            'year': exam_year,
            'inspection_center': inspection_center_id,
            'inspection_room': inspection_room_id,
        }
        
        return context


def get_dashboard_subjects_by_exam_class(request):
    """Ajax view to get subjects for dashboard filtering"""
    exam_class_id = request.GET.get('exam_class')
    inspection_center_id = request.GET.get('inspection_center')
    
    subjects = []
    if exam_class_id and inspection_center_id:
        subjects = InspectionCenter.objects.filter(
            exam_class_id=exam_class_id,
            id=inspection_center_id
        ).values_list('subject__id', 'subject__name')
    
    return JsonResponse(list(subjects), safe=False)


def get_inspection_rooms(request):
    """Ajax view to get inspection rooms for selected center"""
    center_id = request.GET.get('center')
    rooms = []
    
    if center_id:
        rooms = InspectionRoom.objects.filter(
            center_id=center_id
        ).values('id', 'name')
        
    return JsonResponse(list(rooms), safe=False)





