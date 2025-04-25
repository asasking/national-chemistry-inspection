from django import forms
from .models import InspectionSession, InspectionRoom
from core.models import Center

class InspectionSessionForm(forms.ModelForm):
    class Meta:
        model = InspectionSession
        fields = [
            'inspection_room',
            'exam_center',
            'subject',
            'subject_session',
            'scripts_counted',
            'isal_present',
            'sitting_plan_present',
            'certificate_of_invigilation_present',
            'present',
            'absent',
            'inspector_initials',
            'exam_year',
            'exam_class',
        ]
        widgets = {
            'exam_year': forms.NumberInput(attrs={'readonly': 'readonly'}),
            'exam_class': forms.Select(attrs={'readonly': 'readonly'}),
            'subject': forms.Select(attrs={'readonly': 'readonly'}),
            'inspector_initials': forms.TextInput(attrs={'placeholder': 'Enter your initials'}),
        }

    def __init__(self, *args, **kwargs):
        # Get initial data passed from the view (e.g., inspection center details)
        inspection_center = kwargs.pop('inspection_center', None)
        super().__init__(*args, **kwargs)
        if inspection_center:
            try:
                self.fields['exam_year'].initial = inspection_center.exam_year
                self.fields['exam_class'].initial = inspection_center.exam_class
                self.fields['subject'].initial = inspection_center.subject
            except AttributeError:
                pass  # Handle cases where inspection_center might not have these attributes

        # Optionally filter exam_center and inspection_room choices based on context if needed
        # For example, if the inspection session is tied to a specific InspectionCenter
        self.fields['inspection_room'].queryset = InspectionRoom.objects.filter(center=inspection_center)
        self.fields['exam_center'].queryset = Center.objects.all() # Or filter based on region etc.

# Formset for handling multiple InspectionSession forms
InspectionSessionFormSet = forms.modelformset_factory(
    InspectionSession,
    form=InspectionSessionForm,
    extra=1,  # Number of empty forms to display initially
    can_delete=True  # Option to delete individual forms in the set
)