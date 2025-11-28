from django import forms
from .models import PairingSession
from inspection.models import InspectionRoom
from core.models import Center
import json


class PairingSessionForm(forms.ModelForm):
    """
    Form for collecting pairing session data (envelope mappings).
    Handles both standalone subjects and session-based subjects.
    """
    class Meta:
        model = PairingSession
        fields = [
            'exam_center',
            'subject',
            'subject_session',
            'exam_class',
            'exam_year',
            'inspection_center',
            'num_envelopes',
            'envelopes_inspected',
            'total_scripts',
        ]
        widgets = {
            'num_envelopes': forms.NumberInput(attrs={
                'class': 'form-control envelope-trigger',
                'placeholder': 'Number of Envelopes',
                'min': '1'
            }),
            'envelopes_inspected': forms.HiddenInput(),
            'exam_center': forms.HiddenInput(),
            'subject': forms.HiddenInput(),
            'subject_session': forms.HiddenInput(),
            'exam_class': forms.HiddenInput(),
            'exam_year': forms.HiddenInput(),
            'inspection_center': forms.HiddenInput(),
            'total_scripts': forms.HiddenInput(),
        }

    def __init__(self, *args, **kwargs):
        inspection_center = kwargs.pop('inspection_center', None)
        super().__init__(*args, **kwargs)
        
        # Make these fields not required since they're populated server-side
        self.fields['inspection_center'].required = False
        self.fields['total_scripts'].required = False
        self.fields['exam_center'].required = False
        self.fields['subject'].required = False
        self.fields['exam_class'].required = False
        self.fields['exam_year'].required = False
        
        print(f"[FORM INIT] Form initialized with inspection_center={inspection_center}")
        
        if inspection_center:
            # Set instance defaults
            self.instance.exam_year = inspection_center.exam_year
            self.instance.exam_class = inspection_center.exam_class
            self.instance.subject = inspection_center.subject
            self.instance.inspection_center = inspection_center
            print(f"[FORM INIT] Instance fields set: exam_year={inspection_center.exam_year}, exam_class={inspection_center.exam_class}, subject={inspection_center.subject}, inspection_center={inspection_center}")

    def clean_envelopes_inspected(self):
        """
        Validate the `envelopes_inspected` JSON structure.
        Accepts either a JSON string or a Python dict.
        Normalizes to a list of envelope dicts and stores it on the form
        as `self.cleaned_envelopes` for use in `clean()` and the view.
        
        If empty or not provided, returns empty list (form will be skipped in view).
        """
        raw = self.cleaned_data.get('envelopes_inspected')
        print(f"\n[FORM CLEAN] clean_envelopes_inspected called")
        print(f"[FORM CLEAN] Raw value type: {type(raw)}, Value: {str(raw)[:100] if raw else 'None'}")
        
        # Handle empty values - check type first before calling strip
        if not raw:
            print(f"[FORM CLEAN] No envelope data - returning empty list")
            self.cleaned_envelopes = []
            return raw
        
        # Check if it's a string and is empty JSON
        if isinstance(raw, str) and raw.strip() == '{}':
            print(f"[FORM CLEAN] Empty JSON dict string - returning empty list")
            self.cleaned_envelopes = []
            return raw

        # If a string, attempt to decode JSON
        if isinstance(raw, str):
            try:
                data = json.loads(raw)
                print(f"[FORM CLEAN] JSON parsed successfully, data keys: {data.keys() if isinstance(data, dict) else 'list'}")
            except Exception as e:
                print(f"[FORM CLEAN] ❌ JSON parse error: {str(e)}")
                raise forms.ValidationError(f'Invalid JSON for envelopes_inspected: {str(e)}')
        else:
            # Already a dict or list, no need to parse
            data = raw
            print(f"[FORM CLEAN] Raw data is already {type(data).__name__}")

        # Accept two shapes: {'envelopes': {...}} or a list of envelopes
        envelopes = []
        if isinstance(data, dict) and 'envelopes' in data:
            # data['envelopes'] may be dict keyed by envelope_x or a list
            envs = data['envelopes']
            print(f"[FORM CLEAN] Found 'envelopes' key, type: {type(envs).__name__}")
            if isinstance(envs, dict):
                # convert dict to list preserving keys
                for key, val in envs.items():
                    entry = dict(val)
                    entry.setdefault('envelope_key', key)
                    envelopes.append(entry)
                print(f"[FORM CLEAN] Converted dict to list, count: {len(envelopes)}")
            elif isinstance(envs, list):
                envelopes = list(envs)
                print(f"[FORM CLEAN] Envelopes is already list, count: {len(envelopes)}")
            else:
                print(f"[FORM CLEAN] ❌ Invalid envelopes structure, type: {type(envs).__name__}")
                raise forms.ValidationError('Invalid envelopes structure')
        elif isinstance(data, list):
            envelopes = list(data)
            print(f"[FORM CLEAN] Data is list, count: {len(envelopes)}")
        else:
            print(f"[FORM CLEAN] ❌ Invalid envelopes payload type: {type(data).__name__}")
            raise forms.ValidationError('Invalid envelopes payload')

        # If no envelopes were provided, return early (form will be skipped)
        if not envelopes:
            print(f"[FORM CLEAN] No envelopes in data - returning empty")
            self.cleaned_envelopes = []
            return raw

        print(f"[FORM CLEAN] Processing {len(envelopes)} envelopes...")
        
        # Validate each envelope entry
        seen_keys = set()
        total_scripts = 0
        for idx, env in enumerate(envelopes):
            # Skip envelopes with empty/default values (user hasn't filled them in)
            inspection_room = env.get('inspection_room') or env.get('inspection_room_id')
            scripts = env.get('scripts') or env.get('scripts_counted') or env.get('scripts_count')
            
            print(f"[FORM CLEAN] Envelope {idx}: room={inspection_room}, scripts={scripts}")
            
            # If both room and scripts are empty, skip this envelope
            if not inspection_room and not scripts:
                print(f"[FORM CLEAN] Envelope {idx}: Skipping (empty)")
                continue
            
            # envelope_no may be present as 'envelope_no' or derived from 'envelope_key'
            envelope_no = env.get('envelope_no') or env.get('envelope_key') or env.get('id')
            if envelope_no is None:
                print(f"[FORM CLEAN] ❌ Envelope {idx}: Missing envelope number")
                raise forms.ValidationError(f'Envelope at position {idx+1} missing envelope number')

            if envelope_no in seen_keys:
                print(f"[FORM CLEAN] ❌ Envelope {idx}: Duplicate number {envelope_no}")
                raise forms.ValidationError(f'Duplicate envelope number "{envelope_no}"')
            seen_keys.add(envelope_no)

            # scripts count validation (only validate if provided)
            if scripts:
                try:
                    scripts_int = int(scripts)
                    if scripts_int < 0:
                        print(f"[FORM CLEAN] ❌ Envelope {idx}: Negative scripts {scripts_int}")
                        raise forms.ValidationError(f'Negative scripts in envelope "{envelope_no}"')
                    total_scripts += scripts_int
                    print(f"[FORM CLEAN] Envelope {idx}: Scripts validated ({scripts_int}), total now {total_scripts}")
                except (ValueError, TypeError):
                    print(f"[FORM CLEAN] ❌ Envelope {idx}: Invalid scripts value {scripts}")
                    raise forms.ValidationError(f'Invalid scripts count for envelope "{envelope_no}"')

        # If no valid envelopes after filtering, treat as empty
        if not seen_keys:
            print(f"[FORM CLEAN] No valid envelopes after filtering")
            self.cleaned_envelopes = []
            self._computed_total_scripts = 0
            return raw

        # store normalized envelopes and computed total for use in clean()/view
        # IMPORTANT: Store the full envelope objects, not just keys
        self.cleaned_envelopes = [env for env in envelopes if env.get('envelope_key') or env.get('envelope_no') or env.get('id') in seen_keys]
        self._computed_total_scripts = total_scripts
        print(f"[FORM CLEAN] ✅ Validation complete: {len(self.cleaned_envelopes)} valid envelopes with full data, total_scripts={total_scripts}")
        return raw

    def clean(self):
        cleaned = super().clean()
        
        print(f"\n[FORM CLEAN MAIN] clean() called")
        print(f"[FORM CLEAN MAIN] cleaned_data keys: {list(cleaned.keys())}")
        print(f"[FORM CLEAN MAIN] inspection_center from cleaned: {cleaned.get('inspection_center')}")
        print(f"[FORM CLEAN MAIN] inspection_center from instance: {getattr(self.instance, 'inspection_center', None)}")
        print(f"[FORM CLEAN MAIN] total_scripts (before): {cleaned.get('total_scripts')}")

        # Ensure num_envelopes is sensible relative to parsed envelopes
        num_envelopes = cleaned.get('num_envelopes')
        envelopes_raw = cleaned.get('envelopes_inspected')

        parsed = getattr(self, 'cleaned_envelopes', [])

        if num_envelopes is not None:
            try:
                num_envelopes_int = int(num_envelopes)
                if num_envelopes_int < 0:
                    self.add_error('num_envelopes', 'Number of envelopes must be non-negative')
            except (ValueError, TypeError):
                self.add_error('num_envelopes', 'Invalid number of envelopes')
        
        # If envelopes were provided, ensure counts align (len <= num_envelopes)
        if parsed and num_envelopes is not None:
            try:
                if len(parsed) > int(num_envelopes):
                    self.add_error('num_envelopes', 'Number of envelopes is less than provided envelopes')
            except Exception:
                pass

        # Set inspection_center from instance if not in cleaned data (server-side value)
        if not cleaned.get('inspection_center') and hasattr(self.instance, 'inspection_center'):
            inspection_center = self.instance.inspection_center
            if inspection_center:
                print(f"[FORM CLEAN MAIN] ✅ Using inspection_center from instance: {inspection_center}")
                cleaned['inspection_center'] = inspection_center
        
        # Attach computed total_scripts into cleaned_data for the view to use
        if hasattr(self, '_computed_total_scripts'):
            cleaned['total_scripts'] = self._computed_total_scripts
            print(f"[FORM CLEAN MAIN] ✅ Set total_scripts from _computed_total_scripts: {self._computed_total_scripts}")
        elif not cleaned.get('total_scripts'):
            cleaned['total_scripts'] = 0
            print(f"[FORM CLEAN MAIN] ℹ️ Set total_scripts to 0 (default)")

        print(f"[FORM CLEAN MAIN] total_scripts (final): {cleaned.get('total_scripts')}")
        print(f"[FORM CLEAN MAIN] inspection_center (final): {cleaned.get('inspection_center')}")
        
        return cleaned

# Formset for handling multiple pairing sessions
PairingSessionFormSet = forms.modelformset_factory(
    PairingSession,
    form=PairingSessionForm,
    extra=0,
    can_delete=False,
    fields=[
        'exam_center',
        'subject',
        'subject_session',
        'exam_class',
        'exam_year',
        'inspection_center',
        'num_envelopes',
        'envelopes_inspected',
        'total_scripts',
    ]
)