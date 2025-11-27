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
        
        if inspection_center:
            # Set instance defaults
            self.instance.exam_year = inspection_center.exam_year
            self.instance.exam_class = inspection_center.exam_class
            self.instance.subject = inspection_center.subject
            self.instance.inspection_center = inspection_center

    def clean_envelopes_inspected(self):
        """
        Validate the `envelopes_inspected` JSON structure.
        Accepts either a JSON string or a Python dict.
        Normalizes to a list of envelope dicts and stores it on the form
        as `self.cleaned_envelopes` for use in `clean()` and the view.
        """
        raw = self.cleaned_data.get('envelopes_inspected')
        if not raw:
            # Treat empty as an empty list (no envelopes yet)
            self.cleaned_envelopes = []
            return raw

        # If a string, attempt to decode JSON
        if isinstance(raw, str):
            try:
                data = json.loads(raw)
            except Exception:
                raise forms.ValidationError('Invalid JSON for envelopes_inspected')
        else:
            data = raw

        # Accept two shapes: {'envelopes': {...}} or a list of envelopes
        envelopes = []
        if isinstance(data, dict) and 'envelopes' in data:
            # data['envelopes'] may be dict keyed by envelope_x or a list
            envs = data['envelopes']
            if isinstance(envs, dict):
                # convert dict to list preserving keys
                for key, val in envs.items():
                    entry = dict(val)
                    entry.setdefault('envelope_key', key)
                    envelopes.append(entry)
            elif isinstance(envs, list):
                envelopes = list(envs)
            else:
                raise forms.ValidationError('Invalid envelopes structure')
        elif isinstance(data, list):
            envelopes = list(data)
        else:
            raise forms.ValidationError('Invalid envelopes payload')

        # Validate each envelope entry
        seen_keys = set()
        total_scripts = 0
        for idx, env in enumerate(envelopes):
            # envelope_no may be present as 'envelope_no' or derived from 'envelope_key'
            envelope_no = env.get('envelope_no') or env.get('envelope_key') or env.get('id')
            if envelope_no is None:
                raise forms.ValidationError(f'Envelope at position {idx+1} missing envelope number')

            if envelope_no in seen_keys:
                raise forms.ValidationError(f'Duplicate envelope number "{envelope_no}"')
            seen_keys.add(envelope_no)

            # scripts count validation
            scripts = env.get('scripts') or env.get('scripts_counted') or env.get('scripts_count')
            try:
                scripts_int = int(scripts or 0)
                if scripts_int < 0:
                    raise forms.ValidationError(f'Negative scripts in envelope "{envelope_no}"')
            except (ValueError, TypeError):
                raise forms.ValidationError(f'Invalid scripts count for envelope "{envelope_no}"')

            total_scripts += scripts_int

        # store normalized envelopes and computed total for use in clean()/view
        self.cleaned_envelopes = envelopes
        self._computed_total_scripts = total_scripts
        return raw

    def clean(self):
        cleaned = super().clean()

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

        # Attach computed total_scripts into cleaned_data for the view to use
        if hasattr(self, '_computed_total_scripts'):
            cleaned['total_scripts'] = self._computed_total_scripts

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