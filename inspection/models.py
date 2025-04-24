from django.db import models
from core.models import Subject
# Create your models here.


class InspectionCenter(models.Model):

    name = models.CharField(max_length=100, unique=True)
    location = models.CharField(max_length=255)
    exam_year = models.PositiveIntegerField(default=2025)  # e.g., 2023
    exam_class = models.ForeignKey('core.ExamClass', on_delete=models.CASCADE, related_name='exam_class_inspected', null=True, blank=True)
    # exam_class = models.ForeignKey(ExamClass, on_delete=models.CASCADE, related_name='inspection_centers')
    # if the single subject is inspected per inspection center then i have assumed so
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='subject_inspected', null=True, blank=True) 

class InspectionRoom(models.Model):
    name = models.CharField(max_length=100, unique=True)
    center = models.ForeignKey(InspectionCenter, on_delete=models.CASCADE)

    def __str__(self):
        return self.name

# inspector assignment models will be held here if the system will be approved
# class Inspector(models.Model):
#     name = models.CharField(max_length=100, unique=True)  
#     contact_number = PhoneNumberField(region=TZ, unique=True)

# class InspectorAssignment(models.Model):
#     inspector = models.ForeignKey(Inspector, on_delete=models.CASCADE)    
#     room = models.ForeignKey(InspectionRoom, on_delete=models.CASCADE)


''' the best practice will involve the inspector assignment only for now'''
# class InspectionSupervisor(models.Model):
#     inspector = models.ForeignKey(Inspector, on_delete=models.CASCADE)
#     center = models.ForeignKey(InspectionCenter, on_delete=models.CASCADE)
'''and so on models will be placed here after the approval of the system'''


class Session(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=10, unique=True, blank=True, null=True)  # e.g 3A

    class Meta:
        ordering = ['name']
    unique_together = ('subject', 'name', 'code')



# the main class for the inspection session will be here:

class InspectionSession(models.Model):
    pass