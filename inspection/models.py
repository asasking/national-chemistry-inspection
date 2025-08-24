from django.db import models
from core.models import Subject, Center, ExamClass
# Create your models here.


class InspectionCenter(models.Model):

    name = models.CharField(max_length=100)
    location = models.CharField(max_length=255)
    exam_year = models.PositiveIntegerField(default=2025)  # e.g., 2023
    exam_class = models.ForeignKey('core.ExamClass', on_delete=models.CASCADE, related_name='exam_class_inspected', null=True, blank=True)
    # exam_class = models.ForeignKey(ExamClass, on_delete=models.CASCADE, related_name='inspection_centers')
    # if the single subject is inspected per inspection center then i have assumed so
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='subject_inspected', null=True, blank=True) 


    def __str__(self):
        return f"{self.name} - {self.location} ({self.exam_year})"
    class Meta:
        ordering = ['name', "subject"]
        unique_together = ('name', 'location', 'exam_year', 'subject', 'exam_class')


class InspectionRoom(models.Model):
    name = models.CharField(max_length=100)
    center = models.ForeignKey(InspectionCenter, on_delete=models.CASCADE)

    def __str__(self):
        return self.name
    class Meta:
        ordering = ['name']
        unique_together = ('name', 'center')
# inspector assignment models will be held here if the system will be approved
# class Inspector(models.Model):
#     name = models.CharField(max_length=100)  
#     contact_number = PhoneNumberField(region=TZ, unique=True)

# class InspectorAssignment(models.Model):
#     inspector = models.ForeignKey(Inspector, on_delete=models.CASCADE)    
#     room = models.ForeignKey(InspectionRoom, on_delete=models.CASCADE)


''' the best practice will involve the inspector assignment only for now'''
# class InspectionSupervisor(models.Model):
#     inspector = models.ForeignKey(Inspector, on_delete=models.CASCADE)
#     center = models.ForeignKey(InspectionCenter, on_delete=models.CASCADE)
'''and so on models will be placed here after the approval of the system'''

# so commented out fields shoul;d have no functions for now instead later.. worry out about these



class Session(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=10, blank=True, null=True)  # e.g 3A
    exam_class = models.ForeignKey(ExamClass, on_delete=models.CASCADE, related_name = "exam_class", blank=True, null=True)
    class Meta:
        ordering = ['name']
        unique_together = ('subject', 'name', 'code', 'exam_class')
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['code'])
        ]
    def __str__(self):
        return f"{self.subject.name} - {self.name} ({self.code})"


# the main class for the inspection session will be here:

class InspectionSession(models.Model):
    
    inspection_room = models.ForeignKey(InspectionRoom, related_name='inspection_sessions', on_delete=models.CASCADE, blank=True, null=True)
    exam_center = models.ForeignKey(Center, on_delete=models.CASCADE, related_name='exam_center_inspection', blank=True, null=True)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='subject_inspection', blank=True, null=True)
    # this field is optional and will be used to link the inspection session with the exam session
    subject_session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name='session_inspection', blank=True, null=True)
    exam_year = models.PositiveIntegerField(default=2025)  # e.g., 2023
    exam_class = models.ForeignKey('core.ExamClass', on_delete=models.CASCADE, related_name='exam_class_inspection', null=True, blank=True)
    # taarifa za ndani ya bahasha
    scripts_counted = models.PositiveIntegerField(default=0)
    isal_present = models.BooleanField(default=False)
    sitting_plan_present = models.BooleanField(default=False)
    certificate_of_invigilation_present = models.BooleanField(default=False)

    # if neeeded to handle the taarifa za nje yaan present and absent reported by the invigilator

    present = models.PositiveIntegerField(default=0)
    absent = models.IntegerField(default=0)
    # 

    # taarifa za mkaguzi

    inspector_initials = models.CharField(max_length=50, blank=True, null=True)
    
    # system fields 

    inspection_date = models.DateTimeField(auto_now_add=True, blank=True, null=True)
    date_modified = models.DateTimeField(auto_now=True, blank=True, null=True)
    



    # other fields

    def __str__(self):
        return f"{self.inspection_room.name} - {self.exam_center.name} ({self.subject.name}) - {self.inspection_date.strftime('%Y-%m-%d')}"
    
    class Meta:
        ordering = ['-inspection_date']
        constraints = [
            models.UniqueConstraint(
                fields=['exam_center', 'subject', 'exam_year', 'exam_class'],
                condition=models.Q(subject_session__isnull=True),
                name='unique_inspection_no_session'
            ),
            models.UniqueConstraint(
                fields=['exam_center', 'subject', 'subject_session', 'exam_year', 'exam_class'],
                condition=models.Q(subject_session__isnull=False),
                name='unique_inspection_with_session'
            ),
        ]

class InspectionRoomSummaries(models.Model):
    # needs to confirm its necesssity 
    # inspection_session = models.ForeignKey(InspectionSession, related_name='room_summaries', on_delete=models.CASCADE, blank=True, null=True)
    inspection_room = models.ForeignKey(InspectionRoom, related_name='room_summaries', on_delete=models.CASCADE)
    exam_centers_inspected = models.IntegerField(default=0)
    total_envelopes_received = models.IntegerField(default=0)
    total_scripts_counted = models.IntegerField(default=0)
    # new fields being added for practical and theory counts summries
    theory_session_summaries = models.JSONField(default=dict, help_text={
        "format": {
            "session_code": {
                "scripts_counted": 0,
                "session_name": "Theory"
            }
        }
    })
    total_practical_scripts_counted = models.IntegerField(
        default=0,
        help_text="Total scripts counted across all practical sessions"
    )


    # no necessity for the subject field in the summaries
    # subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='subject_inspection_room', blank=True, null=True)
    
    # checking for documents issues




    exam_sessions_missing_ISAL=models.IntegerField(default=0)
    exam_sessions_missing_sitting_plan = models.IntegerField(default=0)
    exam_sessions_missing_certificate_of_invigilation =models.IntegerField(default=0)
    total_missing_documents = models.IntegerField(default=0)


    def get_theory_scripts_by_session(self, session_code):
        """Get scripts counted for a specific theory session"""
        return self.theory_session_summaries.get(session_code, {}).get('scripts_counted', 0)
    def __str__(self):
        theory_counts = [
            f"Theory {code}: {data['scripts_counted']}" 
            for code, data in self.theory_session_summaries.items()
        ]
        theory_summary = " | ".join(theory_counts) if theory_counts else "No theory sessions"
        
        return (
            f"{self.inspection_room.name} - "
            f"Centers: {self.exam_centers_inspected} | "
            f"Envelopes: {self.total_envelopes_received} | "
            f"Total Scripts: {self.total_scripts_counted} | "
            f"Theory: ({theory_summary}) | "
            f"Practical Total: {self.total_practical_scripts_counted}"
        )
    
class InspectionCenterSummaries(models.Model):
    inspection_center = models.ForeignKey(InspectionCenter, related_name="inspection_center_summaries", on_delete=models.CASCADE,)
    total_envelopes_received = models.IntegerField(default=0)
    total_exam_centers_inspected = models.IntegerField(default=0)
    
    theory_session_summaries = models.JSONField(default=dict, help_text={
        "format": {
            "session_code": {
                "scripts_counted": 0,
                "session_name": "Theory"
            }
        }
    })
    # Practical sessions summary
    total_practical_scripts_counted = models.IntegerField(
        default=0,
        help_text="Total scripts counted across all practical sessions"
    )
    

    inspection_session_missing_ISAL = models.IntegerField(default=0)
    inspection_session_missing_sitting_plan = models.IntegerField(default=0)
    inspection_session_missing_certificate_of_invigilation = models.IntegerField(default=0)
    total_document_issues = models.IntegerField(default=0)
    total_inspection_rooms = models.IntegerField(default=0)
    total_presentees = models.IntegerField(default=0)
    total_scripts_counted = models.IntegerField(default=0)
    total_absentees = models.IntegerField(default=0)

    def get_theory_scripts_by_session(self, session_code):
        """Get scripts counted for a specific theory session"""
        return self.theory_session_summaries.get(session_code, {}).get('scripts_counted', 0)

    def __str__(self):
        theory_counts = [
            f"Theory {code}: {data['scripts_counted']}" 
            for code, data in self.theory_session_summaries.items()
        ]
        theory_summary = " | ".join(theory_counts) if theory_counts else "No theory sessions"
        
        return (
            f"{self.inspection_center.name} - "
            f"Centers: {self.total_exam_centers_inspected} | "
            f"Rooms: {self.total_inspection_rooms} | "
            f"Theory: ({theory_summary}) | "
            f"Practical Total: {self.total_practical_scripts_counted} | "
            f"Present: {self.total_presentees} | "
            f"Absent: {self.total_absentees}"
        )


    
