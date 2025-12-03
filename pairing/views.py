from django.shortcuts import render, redirect, get_object_or_404
from . models import PairingSession
from .forms import PairingSessionFormSet
from django.views.decorators.http import require_http_methods

from core.models import CenterRegistration, ExamClass, Subject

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
    sessions = Session.objects.filter(subject=inspection_center.subject, exam_class=inspection_center.exam_class) if has_sessions else None
    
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






''''

    # --- PREVIOUS NON-ATOMIC IMPLEMENTATION (FOR REFERENCE) ---
    ##########################################################################
        # Determine if subject_session is provided
    if not subject_session:
        print("[PAIRING AJAX POST] Case 1: Creating/updating without subject_session")
        print(f"[PAIRING AJAX POST] Lookup params: exam_center={exam_center_id}, subject={subject_id}, exam_class={exam_class_id}, exam_year={inspection_center.exam_year}")
        pairing_session, created = PairingSession.objects.get_or_create(
            exam_center=exam_center,
            subject=subject,
            exam_class=exam_class,
            exam_year=inspection_center.exam_year,
            subject_session=None,
            defaults={
                "num_envelopes": num_envelopes,
                "inspection_center": inspection_center,
            }
        )
        print(f"[PAIRING AJAX POST] ✅ PairingSession retrieved/created (ID: {pairing_session.id}, created: {created})")
    else:
        # Case 2: subject_session is NOT NULL
        print("[PAIRING AJAX POST] Case 2: Creating/updating with subject_session")
        print(f"[PAIRING AJAX POST] Lookup params: exam_center={exam_center_id}, subject={subject_id}, subject_session={subject_session_id}, exam_class={exam_class_id}, exam_year={inspection_center.exam_year}")
        pairing_session, created = PairingSession.objects.get_or_create(
            exam_center=exam_center,
            subject=subject,
            subject_session=subject_session,
            exam_class=exam_class,
            exam_year=inspection_center.exam_year,
            defaults={
                "num_envelopes": num_envelopes,
                "inspection_center": inspection_center,
            }
        )
        print(f"[PAIRING AJAX POST] ✅ PairingSession retrieved/created (ID: {pairing_session.id}, created: {created})")

    # Update envelopes state
    if envelopes_json:
        print("[PAIRING AJAX POST] Processing envelope data...")
        try:
            parsed_data = json.loads(envelopes_json)
            print(f"[PAIRING AJAX POST] ✅ JSON parsed successfully")
            print(f"[PAIRING AJAX POST] Parsed data structure keys: {parsed_data.keys() if isinstance(parsed_data, dict) else 'list'}")
            
            # Handle both list format [...] and dict format {"envelopes": [...]}
            if isinstance(parsed_data, dict) and "envelopes" in parsed_data:
                envelopes_data = parsed_data["envelopes"]
                print(f"[PAIRING AJAX POST] Extracted envelopes from dict: {len(envelopes_data)} items")
            elif isinstance(parsed_data, list):
                envelopes_data = parsed_data
                print(f"[PAIRING AJAX POST] Using envelopes as list: {len(envelopes_data)} items")
            else:
                # Fallback or empty if structure is unexpected
                envelopes_data = []
                print(f"[PAIRING AJAX POST] ⚠️ Unexpected structure, using empty list")

            # --- CRITICAL: MERGE LOGIC FOR COLLABORATIVE FILLING ---
            print("[PAIRING AJAX POST] ⚠️ MERGE MODE: Merging with existing envelopes")
            
            # Get existing envelopes
            existing_envelopes = pairing_session.envelopes_inspected or {'envelopes': {}}
            if isinstance(existing_envelopes, dict) and 'envelopes' in existing_envelopes:
                existing_envelopes_dict = existing_envelopes['envelopes']
            else:
                existing_envelopes_dict = {}
            
            print(f"[PAIRING AJAX POST] Existing envelopes count: {len(existing_envelopes_dict)}")
            
            # Merge new envelopes with existing ones
            # envelopes_data can be a list or dict
            if isinstance(envelopes_data, list):
                # Convert list back to dict format (envelope_1, envelope_2, etc.)
                new_envelopes_dict = {}
                for idx, envelope in enumerate(envelopes_data, 1):
                    new_envelopes_dict[f'envelope_{idx}'] = envelope
                print(f"[PAIRING AJAX POST] Converted list to dict format: {len(new_envelopes_dict)} items")
            else:
                new_envelopes_dict = envelopes_data if isinstance(envelopes_data, dict) else {}
            
            # Merge: for each envelope key in the range, keep existing or use new
            merged_envelopes = {}
            total_num = pairing_session.num_envelopes
            
            for i in range(1, total_num + 1):
                envelope_key = f'envelope_{i}'
                
                # If new envelope has data for this slot and it's not empty, use it
                if envelope_key in new_envelopes_dict and new_envelopes_dict[envelope_key]:
                    new_data = new_envelopes_dict[envelope_key]
                    # Only update if user actually filled in something
                    if (new_data.get('scripts') or new_data.get('inspector_initials')):
                        merged_envelopes[envelope_key] = new_data
                        print(f"[PAIRING AJAX POST] Envelope {i}: ✅ Using NEW data")
                    else:
                        # Empty submission, keep existing
                        if envelope_key in existing_envelopes_dict:
                            merged_envelopes[envelope_key] = existing_envelopes_dict[envelope_key]
                            print(f"[PAIRING AJAX POST] Envelope {i}: ✅ Keeping EXISTING (new was empty)")
                        else:
                            merged_envelopes[envelope_key] = new_data
                            print(f"[PAIRING AJAX POST] Envelope {i}: ℹ️ Using new (empty)")
                # If no new data, keep existing
                elif envelope_key in existing_envelopes_dict:
                    merged_envelopes[envelope_key] = existing_envelopes_dict[envelope_key]
                    print(f"[PAIRING AJAX POST] Envelope {i}: ✅ Keeping EXISTING")
                else:
                    # Neither old nor new - create empty placeholder
                    merged_envelopes[envelope_key] = {
                        'inspection_room': '',
                        'scripts': '',
                        'inspector_initials': '',
                        'remark': ''
                    }
                    print(f"[PAIRING AJAX POST] Envelope {i}: ℹ️ Created empty placeholder")
            
            # --- CRITICAL ADDITION: Calculate total scripts from MERGED data ---
            total_scripts = 0
            print(f"[PAIRING AJAX POST] Calculating total scripts from {len(merged_envelopes)} merged envelopes...")
            for idx, (env_key, envelope) in enumerate(merged_envelopes.items()):
                try:
                    scripts_val = envelope.get('scripts', 0) or 0
                    scripts_int = int(scripts_val)
                    total_scripts += scripts_int
                    print(f"[PAIRING AJAX POST] {env_key}: scripts={scripts_int}, running total={total_scripts}")
                except (ValueError, TypeError) as e:
                    print(f"[PAIRING AJAX POST] ⚠️ {env_key}: Invalid scripts value '{envelope.get('scripts', 0)}' - {str(e)}")
                    pass 
            # -------------------------------------------
            
            print(f"[PAIRING AJAX POST] ✅ Merged total scripts: {total_scripts}")
            pairing_session.total_scripts = total_scripts
            pairing_session.envelopes_inspected = {"envelopes": merged_envelopes}
            print(f"[PAIRING AJAX POST] ✅ Merged envelope data set on pairing_session")
            
        except json.JSONDecodeError as e:
            print(f"[PAIRING AJAX POST] ❌ JSON decode error: {str(e)}")
            print("="*80 + "\n")
            return JsonResponse({"error": "Invalid envelopes JSON"}, status=400)

    # CRITICAL: Only update num_envelopes if this is a NEW session
    # If updating existing session, preserve the original num_envelopes count
    if created:
        pairing_session.num_envelopes = num_envelopes
        print(f"[PAIRING AJAX POST] ✅ NEW session: Set num_envelopes: {num_envelopes}")
    else:
        print(f"[PAIRING AJAX POST] ℹ️ EXISTING session: Preserving original num_envelopes: {pairing_session.num_envelopes}")
        print(f"[PAIRING AJAX POST]    (User submitted {num_envelopes}, but keeping {pairing_session.num_envelopes} from original)")
    
    print("[PAIRING AJAX POST] Saving pairing_session to database...")
    pairing_session.save()
    print(f"[PAIRING AJAX POST] ✅ Pairing session saved successfully (ID: {pairing_session.id})")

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

'''