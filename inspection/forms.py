from django import forms
from .models import InspectionSession, InspectionRoom, Session
from core.models import Center

class InspectionSessionForm(forms.ModelForm):
    class Meta:
        model = InspectionSession
        fields = [
            'inspection_room',
            'exam_center',
            'scripts_counted',
            'isal_present',
            'sitting_plan_present',
            'certificate_of_invigilation_present',
            'present',
            'absent',
            'inspector_initials',
            'subject_session',  # Keep this in fields but handle visibility in template
        ]
        widgets = {
            'scripts_counted': forms.NumberInput(attrs={'class': 'form-control'}),
            'present': forms.NumberInput(attrs={'class': 'form-control'}),
            'absent': forms.NumberInput(attrs={'class': 'form-control'}),
            'isal_present': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'sitting_plan_present': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'certificate_of_invigilation_present': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'inspector_initials': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter your initials'
            }),
        }

    def __init__(self, *args, **kwargs):
        inspection_center = kwargs.pop('inspection_center', None)
        super().__init__(*args, **kwargs)
        
        if inspection_center:
            # Filter inspection rooms for this center
            self.fields['inspection_room'].queryset = InspectionRoom.objects.filter(
                center=inspection_center
            )
            
            # Filter exam centers based on registrations
            self.fields['exam_center'].queryset = Center.objects.filter(
                registrations__exam_class=inspection_center.exam_class,
                registrations__subject=inspection_center.subject,
                registrations__exam_year=inspection_center.exam_year
            ).distinct()

            # Filter sessions for this subject
            self.fields['subject_session'].queryset = Session.objects.filter(
                subject=inspection_center.subject
            )

            # Set initial values
            self.instance.exam_year = inspection_center.exam_year
            self.instance.exam_class = inspection_center.exam_class
            self.instance.subject = inspection_center.subject

# Modified formset configuration
InspectionSessionFormSet = forms.modelformset_factory(
    InspectionSession,
    form=InspectionSessionForm,
    extra=0,  # No extra empty forms
    can_delete=False,
    fields=[
        'inspection_room',
        'exam_center',
        'scripts_counted',
        'isal_present',
        'sitting_plan_present',
        'certificate_of_invigilation_present',
        'present',
        'absent',
        'inspector_initials',
        'subject_session',
    ]
)