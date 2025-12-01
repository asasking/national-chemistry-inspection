from django.db import models
from core.models import ExamClass, Center, Subject, CenterRegistration
from django.db.models import Q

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
        default=2025,
        blank=False,
        null=False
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
        default=0
    )
    first_paired_at = models.DateTimeField(
        auto_now_add=True
    )
    lastly_paired = models.DateTimeField(
        auto_now=True
    )


    def __str__(self):
        return f'pairing for {self.subject} - {self.exam_center}'
    
    class Meta:
        verbose_name = "pairing session"
        verbose_name_plural = "pairing sessions"

        constraints = [
            # Case 1: subject_session IS NULL
            models.UniqueConstraint(
                fields=["exam_center", "subject", "exam_class", "inspection_center", "exam_year"],
                condition=Q(subject_session__isnull=True),
                name="unique_pairing_without_session"
            ),
            # Case 2: subject_session IS NOT NULL
            models.UniqueConstraint(
                fields=["exam_center", "subject", "subject_session", "exam_class", "inspection_center", "exam_year"],
                condition=Q(subject_session__isnull=False),
                name="unique_pairing_with_session"
            ),
        ]
        indexes = [
        models.Index(fields=["exam_center", "exam_year"]),
        models.Index(fields=["subject", "exam_class"]),
    ]
    # inspection center details

    