from django.db import models
from core.models import ExamClass, Center, Subject, CenterRegistration


# commented to  avoid possibility of circular imports
#from inspection.models import Session, InspectionCenter, InspectionRoom
# Create your models here.



class PairingSession(models.Model):
    exam_center = models.ForeignKey(
        CenterRegistration,
        on_delete=models.CASCADE,
        related_name="pairingsession",
        blank=False,
        null=False
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name="subjectpaired"
    )
    subject_session = models.ForeignKey(
        'inspection.Session',
        on_delete=models.CASCADE,
        related_name="pairedsession",
        blank=True,
        null=True
    )
    exam_class = models.ForeignKey(
        ExamClass,
        on_delete=models.CASCADE,
        related_name= "pairedclass",
        blank=True,
        null=True
    )
    exam_year = models.PositiveIntegerField(
        default=2025
    )


    inspection_center = models.ForeignKey('inspection.InspectionCenter',
                                          on_delete=models.CASCADE,
                                          related_name="pairingcenter")
    num_envelopes = models.IntegerField(
    )
    
    envelopes_inspected = models.JSONField(
        default=dict,
        blank=True,
        null=True
    )
    total_scripts = models.PositiveIntegerField(
        blank=True,
        null=True
    )
    first_paired_at = models.DateTimeField(
        auto_now_add=True
    )
    lastly_paired = models.DateTimeField(
        auto_now=True
    )


    def __str__(self):
        return "pairing for "+ self.subject + " - " + self.exam_center
    # inspection center details

    