from django.shortcuts import render, redirect, get_object_or_404
from . models import PairingSession
from .forms import PairingSessionFormSet
from django.views.decorators.http import require_http_methods

from core.models import CenterRegistration, ExamClass, Subject, Center

from core.validators import validate_inspection_center_details, get_subjects_by_exam_class_data
from inspection.models import InspectionCenter, Session
from django.contrib import messages
from django.urls import reverse
from django.http import JsonResponse
from django.db import IntegrityError
from django.db import transaction
import json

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


def get_inspection_rooms(request):
    """
    Fetches inspection rooms for a given inspection center.
    Used to populate the room dropdown in envelope row creation.
    
    Request params:
    - inspection_center_id: int
    
    Response:
    {
        'rooms': [
            {'id': int, 'name': str},
            ...
        ]
    }
    """
    inspection_center_id = request.GET.get('inspection_center_id')
    
    if not inspection_center_id:
        return JsonResponse({'error': 'inspection_center_id is required'}, status=400)
    
    try:
        inspection_center = get_object_or_404(InspectionCenter, id=inspection_center_id)
        rooms = inspection_center.inspectionroom_set.all().values('id', 'name')
        rooms_list = [{'id': room['id'], 'name': room['name']} for room in rooms]
        return JsonResponse({'rooms': rooms_list})
    except Exception as e:
        return JsonResponse({'error': f'Error fetching rooms: {str(e)}'}, status=500)


def create_envelopes(request):
    """
    AJAX endpoint to generate envelope JSON structure.
    Called when user enters number of envelopes.
    
    Request payload:
    {
        'num_envelopes': int,
        'inspection_center_id': int,
        'subject_session_id': int or null,
        'center_registration_id': int
    }
    
    Response:
    {
        'success': bool,
        'envelope_structure': {
            'number_of_envelopes': int,
            'envelopes': {
                'envelope_1': {'inspector_initials': '', 'inspection_room': '', 'scripts': '', 'remark': ''},
                'envelope_2': {...},
                ...
            }
        },
        'envelope_count': int
    }
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'POST method required'}, status=400)
    
    try:
        num_envelopes = request.POST.get('num_envelopes')
        
        # Validate input
        if not num_envelopes:
            return JsonResponse({'error': 'Number of envelopes is required'}, status=400)
        
        try:
            num_envelopes = int(num_envelopes)
            if num_envelopes <= 0:
                return JsonResponse({'error': 'Number of envelopes must be greater than 0'}, status=400)
        except ValueError:
            return JsonResponse({'error': 'Number of envelopes must be an integer'}, status=400)
        
        # Create envelope JSON structure
        envelope_structure = {
            'number_of_envelopes': num_envelopes,
            'envelopes': {}
        }
        
        # Generate envelope objects
        for i in range(1, num_envelopes + 1):
            envelope_key = f'envelope_{i}'
            envelope_structure['envelopes'][envelope_key] = {
                'inspector_initials': '',
                'inspection_room': '',
                'scripts': '',
                'remark': ''
            }
        
        return JsonResponse({
            'success': True,
            'envelope_structure': envelope_structure,
            'envelope_count': num_envelopes
        })
    
    except Exception as e:
        return JsonResponse({'error': f'Error creating envelopes: {str(e)}'}, status=500)



@require_http_methods(['GET', 'POST'])
def handle_pairing(request):
    """
    Main pairing session entry view.
    Handles both GET (display form) and POST (save pairing sessions).
    
    this view is to handle the fill and save feature of 
    the pairing process rather than waiting for the whole sheet to be completed
    
    """
    inspection_center_id = request.session.get('validated_inspection_center_id')
    if not inspection_center_id:
        messages.error(request, 'Your session for submitting data has either expired or was not started.')
        return redirect(reverse('pairing:validate_pairing'))

    inspection_center = get_object_or_404(InspectionCenter, id=inspection_center_id)
    
    # Check if subject has sessions
    has_sessions = Session.objects.filter(
        subject=inspection_center.subject, 
        exam_class=inspection_center.exam_class
    ).exists()
    sessions = Session.objects.filter(subject=inspection_center.subject, exam_class=inspection_center.exam_class).order_by('code') if has_sessions else None
    
    # Get center registrations for this subject/class/year
    center_registrations = CenterRegistration.objects.filter(
        exam_class=inspection_center.exam_class,
        subject=inspection_center.subject,
        exam_year=inspection_center.exam_year
    ).select_related('center').order_by('center__Center_number', 'center__name')

    if not center_registrations.exists():
        messages.error(request, 'No registered centers found for this exam class and subject.')
        return redirect(reverse('pairing:validate_pairing'))

    if request.method == 'POST':
        '''print("\n" + "="*80)
        print("[PAIRING POST] Form submission received")
        print(f"[PAIRING POST] Request POST data keys: {list(request.POST.keys())}")
        print(f"[PAIRING POST] Inspection center ID: {inspection_center.id}")'''
        
        formset = PairingSessionFormSet(request.POST, form_kwargs={
            'inspection_center': inspection_center
        }, queryset=PairingSession.objects.none())
        
        # print(f"[PAIRING POST] Formset created with {len(formset)} forms")
        
        # Prefer surfacing form-level errors to the user. If invalid, render page with errors.
        if not formset.is_valid():
            '''print("\n[PAIRING POST] ❌ FORMSET VALIDATION FAILED")
            print(f"[PAIRING POST] Formset errors: {formset.errors}")
            print(f"[PAIRING POST] Non-form errors: {formset.non_form_errors()}")
            print(f"[PAIRING POST] Total forms in formset: {len(formset.forms)}")'''
            
            for idx, form in enumerate(formset.forms):
                '''print(f"\n[PAIRING POST] --- Form {idx} ---")
                print(f"[PAIRING POST] Form.is_bound: {form.is_bound}")
                print(f"[PAIRING POST] Form.is_valid(): {form.is_valid()}")'''
                if form.errors:
                    # Print field-specific errors
                    pass
                if form.cleaned_data:
                    env_data = form.cleaned_data.get('envelopes_inspected')
                    env_preview = str(env_data)[:100] if env_data else 'None'
                    # print(f"[PAIRING POST] envelopes_inspected: {env_preview}...")
                    # print(f"[PAIRING POST] num_envelopes: {form.cleaned_data.get('num_envelopes')}")
            
            # Log form errors for debugging
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Formset errors: {formset.errors}")
            logger.error(f"Formset non-form errors: {formset.non_form_errors()}")
            
            # Instead of just showing a generic error, show specific field errors in the formset
            messages.error(request, 'There were errors in the submitted data. Please correct highlighted fields.')
            # Re-render with the formset that has errors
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
            return render(request, 'pairing_session_sheet.html', context)
        else:
            # print("\n[PAIRING POST] ✅ FORMSET VALIDATION PASSED")
            sessions_saved = 0
            sessions_skipped = 0
            sessions_errored = 0
            error_messages = []

            for form_idx, form in enumerate(formset):
                # print(f"\n[PAIRING POST] Processing form {form_idx}...")
                # Use cleaned envelopes set by the form validators
                parsed_envelopes = getattr(form, 'cleaned_envelopes', [])
                num_envelopes = form.cleaned_data.get('num_envelopes')
                exam_center = form.cleaned_data.get('exam_center')
                
                '''print(f"[PAIRING POST] Form {form_idx}: exam_center={exam_center}, num_envelopes={num_envelopes}")
                print(f"[PAIRING POST] Form {form_idx}: parsed_envelopes count={len(parsed_envelopes)}")'''

                # Skip forms with no envelope data and no num_envelopes provided
                if not parsed_envelopes and not num_envelopes:
                    #print(f"[PAIRING POST] Form {form_idx}: ⏭️ SKIPPED (no envelope data or num_envelopes)")
                    sessions_skipped += 1
                    continue

                # print(f"[PAIRING POST] Form {form_idx}: Creating pairing_session object...")
                pairing_session = form.save(commit=False)
                pairing_session.exam_year = inspection_center.exam_year
                pairing_session.exam_class = inspection_center.exam_class
                pairing_session.subject = inspection_center.subject
                pairing_session.inspection_center = inspection_center
                # print(f"[PAIRING POST] Form {form_idx}: exam_year={pairing_session.exam_year}, exam_class={pairing_session.exam_class}")
                

                if form.cleaned_data.get('subject_session'):
                    pairing_session.subject_session = form.cleaned_data['subject_session']

                # Attach normalized envelope payload and computed total
                try:
                    # Get the cleaned envelopes from the form - these should include full details
                    envelopes_list = getattr(form, 'cleaned_envelopes', [])
                    
                    # If envelopes_list contains full envelope dicts, use them directly
                    # Otherwise, they might be keys - in that case, parse from cleaned_data
                    if envelopes_list and isinstance(envelopes_list[0], dict):
                        envelope_data = envelopes_list
                    else:
                        # Fall back to parsing from the raw envelopes_inspected data
                        raw_envelopes = form.cleaned_data.get('envelopes_inspected')
                        if isinstance(raw_envelopes, dict) and 'envelopes' in raw_envelopes:
                            envelope_data = list(raw_envelopes['envelopes'].values()) if isinstance(raw_envelopes['envelopes'], dict) else raw_envelopes['envelopes']
                        else:
                            envelope_data = []
                    
                    # Store the full payload with all envelope details
                    payload = {'envelopes': envelope_data}
                    pairing_session.envelopes_inspected = payload
                    pairing_session.total_scripts = form.cleaned_data.get('total_scripts', 0) or 0
                    
                    # print(f"[PAIRING POST] Form {form_idx}: Payload stored with {len(payload.get('envelopes', []))} envelopes")
                    if envelope_data:
                    #     print(f"[PAIRING POST] Form {form_idx}: First envelope sample: {str(envelope_data[0])[:100]}...")
                    # print(f"[PAIRING POST] Form {form_idx}: total_scripts={pairing_session.total_scripts}")
                        pass
                except Exception as e:
                    # print(f"[PAIRING POST] Form {form_idx}: ❌ Error setting payload: {str(e)}")
                    import traceback
                    traceback.print_exc()
                    pairing_session.envelopes_inspected = {}
                    pairing_session.total_scripts = 0

                # Save within an atomic block per form to avoid partial writes
                try:
                    # print(f"[PAIRING POST] Form {form_idx}: Saving to database...")
                    with transaction.atomic():
                        pairing_session.save()
                    # print(f"[PAIRING POST] Form {form_idx}: ✅ SAVED (ID: {pairing_session.id})")
                    sessions_saved += 1
                except IntegrityError as e:
                    # print(f"[PAIRING POST] Form {form_idx}: ❌ IntegrityError - {str(e)}")
                    sessions_errored += 1
                    error_detail = 'A pairing session for the given subject/subsession at the given center already exists.'
                    # Try to attach more context
                    try:
                        center_name = pairing_session.exam_center.center.name
                    except Exception:
                        center_name = 'N/A'
                    error_messages.append(
                        f"Center: {center_name}, Subject Session: {getattr(pairing_session.subject_session, 'name', 'N/A')} - {error_detail}"
                    )

            '''# Report results
            print(f"\n[PAIRING POST] ===== SUBMISSION SUMMARY =====")
            print(f"[PAIRING POST] Sessions Saved: {sessions_saved}")
            print(f"[PAIRING POST] Sessions Skipped: {sessions_skipped}")
            print(f"[PAIRING POST] Sessions Errored: {sessions_errored}")
            print(f"[PAIRING POST] ============================\n")'''
            
            if sessions_saved > 0 or sessions_errored > 0:
                success_message = f'Successfully saved {sessions_saved} pairing sessions.'
                if sessions_skipped > 0:
                    success_message += f' {sessions_skipped} incomplete sessions were skipped.'
                if sessions_errored > 0:
                    error_message = f' {sessions_errored} existing pairing sessions were not saved.'
                    if error_messages:
                        error_message += " Details: " + ", ".join(error_messages)
                    messages.warning(request, error_message)
                messages.success(request, success_message)
                # Remove validation guard so user must revalidate next time
                try:
                    del request.session['validated_inspection_center_id']
                except KeyError:
                    pass
                return redirect('pairing:handle_pairing')
            else:
                messages.warning(
                    request,
                    'No pairing sessions were saved. Please fill in envelope details for at least one session.'
                )

    else:
        # GET request - display the form
        initial_data = []

        if not has_sessions:
            # Handle standalone subjects
            for reg in center_registrations:
                initial_data.append({
                    'exam_center': reg,
                    'subject': inspection_center.subject,
                    'exam_class': inspection_center.exam_class,
                    'inspection_center': inspection_center,
                    'num_envelopes': None,
                    'envelopes_inspected': None,
                    'total_scripts': None,
                })
        else:
            # Handle subjects with sessions
            for reg in center_registrations:
                for session in sessions:
                    initial_data.append({
                        'exam_center': reg,
                        'subject': inspection_center.subject,
                        'subject_session': session,
                        'exam_class': inspection_center.exam_class,
                        'inspection_center': inspection_center,
                        'num_envelopes': None,
                        'envelopes_inspected': None,
                        'total_scripts': None,
                    })

        # Create formset with initial data
        formset = PairingSessionFormSet(
            queryset=PairingSession.objects.none(),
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
    
    return render(request, 'pairing_session_sheet.html', context)




def get_existing_pairing_session(request):
    """
    AJAX GET endpoint to retrieve an existing pairing session.
    Used to load previously saved data for collaborative multi-user filling.
    
    Query params:
    - inspection_center_id: int
    - center_registration_id: int (exam_center)
    - subject_id: int
    - exam_class_id: int
    - exam_year: int
    - subject_session_id: int (optional - null for standalone subjects)
    
    Response:
    {
        'exists': bool,
        'pairing_session': {
            'id': int,
            'num_envelopes': int,
            'envelopes_inspected': {...},
            'total_scripts': int,
            'filled_envelopes': ['envelope_1', 'envelope_3'],  # which are complete
            'pending_envelopes': ['envelope_2', 'envelope_4']   # which are empty
        }
    }
    """
    print("\n" + "="*80)
    print("[GET SESSION] Attempting to retrieve existing pairing session")
    
    inspection_center_id = request.GET.get("inspection_center_id")
    center_registration_id = request.GET.get("center_registration_id")
    subject_id = request.GET.get("subject_id")
    exam_class_id = request.GET.get("exam_class_id")
    exam_year = request.GET.get("exam_year", 2025)
    subject_session_id = request.GET.get("subject_session_id")  # optional
    
    print(f"[GET SESSION] Params: center_reg={center_registration_id}, subject={subject_id}, session={subject_session_id}")
    
    try:
        # Validate required IDs
        if not all([inspection_center_id, center_registration_id, subject_id, exam_class_id]):
            print("[GET SESSION] ❌ Missing required parameters")
            return JsonResponse({'exists': False})
        
        # Resolve foreign keys
        exam_center = get_object_or_404(CenterRegistration, id=center_registration_id)
        subject = get_object_or_404(Subject, id=subject_id)
        exam_class = get_object_or_404(ExamClass, id=exam_class_id)
        inspection_center = get_object_or_404(InspectionCenter, id=inspection_center_id)
        
        # Build query based on whether it's a session-based or standalone subject
        if subject_session_id:
            # Session-based subject
            subject_session = Session.objects.filter(id=subject_session_id).first()
            if not subject_session:
                print(f"[GET SESSION] ⚠️ Session {subject_session_id} not found")
                return JsonResponse({'exists': False})
            
            pairing_session = PairingSession.objects.filter(
                exam_center=exam_center,
                subject=subject,
                subject_session=subject_session,
                exam_class=exam_class,
                exam_year=exam_year,
                inspection_center=inspection_center
            ).first()
            print(f"[GET SESSION] Query: with session_id={subject_session_id}")
        else:
            # Standalone subject
            pairing_session = PairingSession.objects.filter(
                exam_center=exam_center,
                subject=subject,
                subject_session=None,
                exam_class=exam_class,
                exam_year=exam_year,
                inspection_center=inspection_center
            ).first()
            print(f"[GET SESSION] Query: standalone (no session)")
        
        if not pairing_session:
            print("[GET SESSION] ℹ️ No existing session found")
            return JsonResponse({'exists': False})
        
        print(f"[GET SESSION] ✅ Found existing session ID: {pairing_session.id}")
        
        # Analyze filled vs pending envelopes
        # CRITICAL: Must iterate through ALL envelopes UP TO num_envelopes, not just the ones in the dict
        envelopes_data = pairing_session.envelopes_inspected or {'envelopes': {}}
        envelopes = envelopes_data.get('envelopes', {})
        
        filled_envelopes = []
        pending_envelopes = []
        
        # Iterate through ALL possible envelope slots (1 to num_envelopes)
        for i in range(1, pairing_session.num_envelopes + 1):
            envelope_key = f'envelope_{i}'
            
            if envelope_key in envelopes:
                envelope_data = envelopes[envelope_key]
                # An envelope is considered "filled" if it has scripts and inspector initials
                if isinstance(envelope_data, dict):
                    scripts = envelope_data.get('scripts', '')
                    initials = envelope_data.get('inspector_initials', '')
                    if scripts and initials:  # both required to mark as filled
                        filled_envelopes.append(envelope_key)
                    else:
                        pending_envelopes.append(envelope_key)
            else:
                # Envelope slot doesn't exist yet, mark as pending
                pending_envelopes.append(envelope_key)
        
        print(f"[GET SESSION] Filled: {len(filled_envelopes)}, Pending: {len(pending_envelopes)}")
        
        response = {
            'exists': True,
            'pairing_session': {
                'id': pairing_session.id,
                'num_envelopes': pairing_session.num_envelopes,
                'envelopes_inspected': envelopes_data,
                'total_scripts': pairing_session.total_scripts,
                'filled_envelopes': filled_envelopes,
                'pending_envelopes': pending_envelopes,
            }
        }
        print(f"[GET SESSION] ✅ Response prepared")
        print("="*80 + "\n")
        return JsonResponse(response)
    
    except Exception as e:
        print(f"[GET SESSION] ❌ Error: {str(e)}")
        print("="*80 + "\n")
        return JsonResponse({'error': str(e), 'exists': False}, status=500)


@require_http_methods(['GET', 'POST'])
def create_or_update_pairing_session(request):
    """
    AJAX endpoint to create or update a PairingSession.
    Handles subjects with and without subject_session.
    
    NEW BEHAVIOR: Merges envelope data instead of replacing it.
    - If session exists, only new/modified envelopes are added
    - Existing completed envelopes are preserved
    - total_scripts is recalculated from all envelopes (old + new)
    """

    if request.method == "GET":
        print("\n" + "="*80)
        print("[PAIRING AJAX GET] Retrieving existing pairing session")
        session_id = request.GET.get("session_id")
        print(f"[PAIRING AJAX GET] Session ID: {session_id}")
        
        pairing_session = get_object_or_404(PairingSession, id=session_id)
        print(f"[PAIRING AJAX GET] ✅ Found session: {pairing_session}")
        
        response_data = {
            "id": pairing_session.id,
            "envelopes": pairing_session.envelopes_inspected.get("envelopes", []),
            "num_envelopes": pairing_session.num_envelopes,
            "exam_center": pairing_session.exam_center.id,
            "subject": pairing_session.subject.id,
            "subject_session": pairing_session.subject_session.id if pairing_session.subject_session else None,
            "exam_class": pairing_session.exam_class.id if pairing_session.exam_class else None,
            "exam_year": pairing_session.exam_year,
            "total_scripts": pairing_session.total_scripts,
        }
        print(f"[PAIRING AJAX GET] Response data: {response_data}")
        print("="*80 + "\n")
        return JsonResponse(response_data)



    # POST: create or update
    print("\n" + "="*80)
    print("[PAIRING AJAX POST] Creating/updating pairing session")
    print(f"[PAIRING AJAX POST] Request POST keys: {list(request.POST.keys())}")
    
    inspection_center_id = request.POST.get("inspection_center_id")
    exam_center_id = request.POST.get("center_registration_id")
    subject_id = request.POST.get("subject_id")
    exam_class_id = request.POST.get("exam_class_id")
    subject_session_id = request.POST.get("subject_session_id")  # optional
    num_envelopes = request.POST.get("num_envelopes")
    envelopes_json = request.POST.get("envelopes")

   

    if not num_envelopes:
        print("[PAIRING AJAX POST] ❌ ERROR: Number of envelopes is required")
        print("="*80 + "\n")
        return JsonResponse({"error": "Number of envelopes is required"}, status=400)
    
    # Convert num_envelopes to int
    try:
        num_envelopes = int(num_envelopes)
    except (ValueError, TypeError):
        print("[PAIRING AJAX POST] ❌ ERROR: Number of envelopes must be an integer")
        print("="*80 + "\n")
        return JsonResponse({"error": "Number of envelopes must be an integer"}, status=400)

    # Validate all required IDs are present
    if not all([inspection_center_id, exam_center_id, subject_id, exam_class_id]):
        print("[PAIRING AJAX POST] ❌ ERROR: Missing required IDs")
        print(f"[PAIRING AJAX POST]  - inspection_center_id: {inspection_center_id}")
        print(f"[PAIRING AJAX POST]  - exam_center_id: {exam_center_id}")
        print(f"[PAIRING AJAX POST]  - subject_id: {subject_id}")
        print(f"[PAIRING AJAX POST]  - exam_class_id: {exam_class_id}")
        print("="*80 + "\n")
        return JsonResponse({"error": "Missing required IDs: check inspection center, exam center, subject, or exam class"}, status=400)

    # Resolve foreign keys
    print("[PAIRING AJAX POST] Resolving foreign keys...")
    try:
        exam_center = get_object_or_404(CenterRegistration, id=exam_center_id)
        subject = get_object_or_404(Subject, id=subject_id)
        inspection_center = get_object_or_404(InspectionCenter, id=inspection_center_id)
        exam_class = get_object_or_404(ExamClass, id=exam_class_id)
        print(f"[PAIRING AJAX POST] ✅ Foreign keys resolved")
    except Exception as e:
        print(f"[PAIRING AJAX POST] ❌ Error resolving foreign keys: {str(e)}")
        print("="*80 + "\n")
        return JsonResponse({"error": f"Error resolving IDs: {str(e)}"}, status=400)

    subject_session = None
    if subject_session_id:
        subject_session = Session.objects.filter(id=subject_session_id).first()
        print(f"[PAIRING AJAX POST] Subject session resolved: {subject_session}")


    # Build common lookup query
    lookup_kwargs = {
        "exam_center": exam_center,
        "subject": subject,
        "exam_class": exam_class,
        "exam_year": inspection_center.exam_year,
        "subject_session": subject_session, 
        "inspection_center": inspection_center, # Add inspection_center to the lookup for consistency
    }
    # --- CRITICAL FIX START: ATOMIC TRANSACTION AND LOCKING ---
    


    try:
        with transaction.atomic():
            pairing_session = None
            created = False

            # 1. ATTEMPT TO FIND AND LOCK THE EXISTING SESSION

            try:
                # CRITICAL: Use select_for_update() to acquire a row-level lock 🔒
                pairing_session =(
                    PairingSession.objects.select_for_update().get(
                        exam_center=exam_center,
                        subject=subject,
                        exam_class=exam_class,
                        exam_year=inspection_center.exam_year,
                        subject_session=subject_session,
                        inspection_center=inspection_center,
                    )
                )
                print(f"[PAIRING AJAX POST] ✅ Existing PairingSession found and locked (ID: {pairing_session.id})")
            except PairingSession.DoesNotExist:
                pairing_session = PairingSession.objects.create(
                    **lookup_kwargs,
                    num_envelopes=num_envelopes,
                )
                created=True
                print(f"[PAIRING AJAX POST] ✅ Created NEW session (ID: {pairing_session.id})")
            
            
            # --- START DATA MERGE (Protected by the lock) ---
            if envelopes_json:
                print(f'processing envelopes data for merging') 
                try:
                    parsed_data = json.loads(envelopes_json)
                    # Logic for extracting envelopes_data (Remains unchanged)
                    if isinstance(parsed_data, dict) and "envelopes" in parsed_data:
                        envelopes_data = parsed_data["envelopes"]
                    elif isinstance(parsed_data, list):
                        envelopes_data = parsed_data
                    else:
                        envelopes_data = []

                    # Get existing envelopes (now guaranteed to be the freshest data due to lock)
                    existing_envelopes = pairing_session.envelopes_inspected or {'envelopes': {}}
                    existing_envelopes_dict = existing_envelopes.get('envelopes', {}) if isinstance(existing_envelopes, dict) else {}
                    
                    # Convert client-side data to dict format (Remains unchanged)
                    new_envelopes_dict = {}
                    if isinstance(envelopes_data, list):
                        for idx, envelope in enumerate(envelopes_data, 1):
                            new_envelopes_dict[f'envelope_{idx}'] = envelope
                    elif isinstance(envelopes_data, dict):
                        new_envelopes_dict = envelopes_data
                    
                    # Merge Logic (Remains largely unchanged, but now operating on locked data)
                    merged_envelopes = {}
                    total_num = pairing_session.num_envelopes 
                    total_scripts = 0

                    for i in range(1, total_num + 1):
                        envelope_key = f'envelope_{i}'
                        new_data = new_envelopes_dict.get(envelope_key)
                        existing_data = existing_envelopes_dict.get(envelope_key)
                        
                        # Preference 1: New data is filled and present
                        if (new_data and (new_data.get('scripts') or new_data.get('inspector_initials'))):
                            merged_envelopes[envelope_key] = new_data
                        # Preference 2: Existing data is present
                        elif existing_data:
                            merged_envelopes[envelope_key] = existing_data
                        # Preference 3: Use empty placeholder (or empty data from new_data if provided empty)
                        else:
                             merged_envelopes[envelope_key] = new_data or { 
                                'inspection_room': '', 'scripts': '', 'inspector_initials': '', 'remark': ''
                            }

                        # Recalculate total scripts
                        scripts_val = merged_envelopes[envelope_key].get('scripts', 0) or 0
                        try:
                            total_scripts += int(scripts_val)
                        except (ValueError, TypeError):
                            pass
                            
                    # Update object properties
                    pairing_session.total_scripts = total_scripts
                    pairing_session.envelopes_inspected = {"envelopes": merged_envelopes}
                    print(f"[PAIRING AJAX POST] ✅ Merged total scripts: {total_scripts}. Data set.")
                except json.JSONDecodeError as e:
                    print(f"[PAIRING AJAX POST] ❌ JSON decode error: {str(e)}")
                    # Reraise to ensure transaction rollback
                    raise e
            # --- Num Envelopes Logic Update ---
            # NOTE: With the manual creation block above, we no longer need the 'if created' check here.
            # num_envelopes is set correctly upon creation and remains fixed afterwards.
            print(f"[PAIRING AJAX POST] ℹ️ Final num_envelopes: {pairing_session.num_envelopes}")
            
            # 3. SAVE THE UPDATED OBJECT (Lock released after save)
            print("[PAIRING AJAX POST] Saving pairing_session to database...")
            pairing_session.save()
            print(f"[PAIRING AJAX POST] ✅ Pairing session saved successfully (ID: {pairing_session.id})")

            # Prepare response data (after successful save)
            response_data = {
                "success": True,
                "created": created,
                "pairing_session_id": pairing_session.id,
                "subject_session": pairing_session.subject_session.id if pairing_session.subject_session else None,
                "envelopes": pairing_session.envelopes_inspected.get("envelopes", []),
                "num_envelopes": pairing_session.num_envelopes,
                "total_scripts": pairing_session.total_scripts,
            }
            print(f"[PAIRING AJAX POST] Response: {response_data}")
            print("="*80 + "\n")
            return JsonResponse(response_data)





    except IntegrityError as e:
        # Handled when two users try to CREATE the session at the exact same moment
        print(f"[PAIRING AJAX POST] ❌ Integrity Error (Concurrent creation): {str(e)}")
        return JsonResponse({"error": "A conflicting session was created simultaneously. Please try reloading the page."}, status=409)

    except Exception as e:
        # Handles exceptions including JSONDecodeError propagated from the merge block
        print(f"[PAIRING AJAX POST] ❌ General Error: {str(e)}")
        return JsonResponse({"error": f"Internal server error during save: {str(e)}"}, status=500)   



@require_http_methods(['GET'])
def print_pairing_sheet(request, inspection_center_id):
    """
    Generates a printable pairing session sheet for an inspection officer.
    
    This view prepares data for printing the pairing sheet which is used by 
    inspection officers to record envelope and script information during the 
    pairing process.
    
    Sheet Structure:
    ================
    HEADER SECTION:
    - Inspection Center Details (name, exam class, subject, exam year)
    - Pairing Officer Details (room, initials) - to be filled by officer
    - Session Information (if subject has sessions)
    
    TABLE STRUCTURE:
    ================
    Fixed Column Group (Exam Center Details):
    - Sequential row number
    - Center Name (from CenterRegistration)
    - Center Number (from CenterRegistration)
    
    Variable Column Group (Envelope Details):
    - Number of Envelopes (to be filled by officer)
    - Envelope Records: Each row allows officer to write "x/n" where:
        * x = envelope number (1 to n)
        * n = total envelopes for that center
        * Example: "1/5 45" means envelope 1 of 5 with 45 scripts
    - Scripts Count (number of scripts per envelope)
    - Remark (optional notes from officer)
    
    SHEET VARIANTS:
    ================
    1. Standalone Subjects (no sessions):
       - Single sheet with all centers for the subject
    
    2. Session-based Subjects:
       - Separate sheet per session
       - Each sheet contains all centers registered for that session
       - Page breaks between sessions for printing
    
    Arguments:
        request: HTTP request object
        inspection_center_id (int): ID of the InspectionCenter (determines subject, exam_class, exam_year)
    
    Context Data:
        inspection_center: InspectionCenter object with subject, exam_class, exam_year, inspection_room
        exam_centers: List of Center objects registered for this subject/class/year (ordered by Center_number, name)
        center_registrations: CenterRegistration objects for this subject/class/year
        has_sessions: Boolean indicating if subject has multiple sessions
        subject_sessions: QuerySet of Session objects (if has_sessions=True)
        pairing_officer_room: InspectionRoom object where pairing officer works (to be filled)
        pairing_officer_initials: Officer's initials placeholder (to be filled)
    
    Template: pairing_session_print_sheet.html
    """
    print("\n" + "="*80)
    print("[PRINT PAIRING SHEET] Request received")
    print(f"[PRINT PAIRING SHEET] inspection_center_id: {inspection_center_id}")
    
    try:
        # Get the inspection center (this determines subject, exam_class, exam_year)
        inspection_center = get_object_or_404(InspectionCenter, id=inspection_center_id)
        print(f"[PRINT PAIRING SHEET] ✅ Inspection center found: {inspection_center}")
        
        # Get all exam centers registered for this subject, exam_class, and exam_year
        # These will be the rows in the pairing sheet
        exam_centers = Center.objects.filter(
            registrations__subject=inspection_center.subject,
            registrations__exam_class=inspection_center.exam_class,
            registrations__exam_year=inspection_center.exam_year
        ).distinct().order_by('Center_number', 'name')
        
        print(f"[PRINT PAIRING SHEET] ✅ Found {exam_centers.count()} exam centers")
        
        # Check if subject has multiple sessions
        # If yes, we'll print separate sheets per session
        subject_sessions = Session.objects.filter(
            subject=inspection_center.subject,
            exam_class=inspection_center.exam_class
        ).order_by('code')
        has_sessions = subject_sessions.exists()
        
        print(f"[PRINT PAIRING SHEET] Subject has sessions: {has_sessions}")
        print(f"[PRINT PAIRING SHEET] Number of sessions: {subject_sessions.count() if has_sessions else 0}")
        
        # Get all center registrations for this subject/class/year
        # These provide the mapping of centers and registered candidate counts
        center_registrations = CenterRegistration.objects.filter(
            subject=inspection_center.subject,
            exam_class=inspection_center.exam_class,
            exam_year=inspection_center.exam_year
        ).select_related('center')
        
        print(f"[PRINT PAIRING SHEET] ✅ Found {center_registrations.count()} center registrations")
        
        # Create a mapping of center_id to CenterRegistration objects for template access
        # This allows template to access both Center data and registered_candidates count
        center_reg_map = {reg.center_id: reg for reg in center_registrations}
        
        print(f"[PRINT PAIRING SHEET] ✅ Center registration map created")
        
        # Build context for template
        context = {
            # Core inspection center data (defines the sheet)
            'inspection_center': inspection_center,
            
            # Center details (table rows)
            'exam_centers': exam_centers,
            'center_registrations': center_reg_map,
            
            # Session information (determines sheet variant)
            'has_sessions': has_sessions,
            'subject_sessions': subject_sessions if has_sessions else None,
            
            # Pairing officer details (to be filled on printed sheet)
            # These are placeholders - the officer fills them manually or via form
            'pairing_officer_room': None,  # Officer selects their inspection room
            'pairing_officer_initials': '',  # Officer writes initials
        }
        
        print(f"[PRINT PAIRING SHEET] ✅ Context prepared with {len(context)} items")
        print("="*80 + "\n")
        
        return render(request, 'pairing_session_print_sheet.html', context)
    
    except Exception as e:
        print(f"[PRINT PAIRING SHEET] ❌ Error: {str(e)}")
        print("="*80 + "\n")
        import traceback
        traceback.print_exc()
        
        messages.error(request, f'Error generating pairing sheet: {str(e)}')
        return redirect(reverse('pairing:validate_pairing'))

def suggest_best_matching_room(request, pairing_session_id, inspection_room_id):
    """
    the ajax view to respond to the dashboard suggetsing the best room for 
    collecting all the envelopes for a given pairing session.
    this is to base on the following criteria:
    .the inspection_room with more envelopes of the given pairingsession.
    .the inspection_room with less matching envelopes for other pairing sessions, it shouuld be preferred if
    the one room matching the 1st sriteria will overflow.
    .bring about balance so as the matching inspection_rooms gets almost equal distribution of the pairing_sessions
    """