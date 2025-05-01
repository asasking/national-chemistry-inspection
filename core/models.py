from django.db import models

# Create your models here.
class ExamClass(models.Model):
    name = models.CharField(max_length=50, unique=True)  # e.g., "Form 4", "Form 6"
    exam_code = models.CharField(max_length=10, unique=True)  # e.g., "CSEE", "ACSEE"
    
    def __str__(self):
        return self.name + " (" + self.exam_code + ")"

class Center(models.Model):
    name = models.CharField(max_length=100)
    Center_number = models.CharField(max_length=100, unique=True)
    

    def __str__(self):
        return self.name
    
    
    class Meta:
        ordering = ['name']
        unique_together = ('name', 'Center_number')


class Subject(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.IntegerField(unique=True)

    def __str__(self):
        return self.name
    
    class Meta:
        ordering = ['name'] 
        unique_together = ('name', 'code')
    




class CenterRegistration(models.Model):
    center = models.ForeignKey(Center, on_delete=models.CASCADE, related_name='registrations')
    exam_class = models.ForeignKey(ExamClass, on_delete=models.CASCADE)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    registered_candidates = models.PositiveIntegerField(default=0)
    exam_year = models.PositiveIntegerField(default=2025)  # e.g., 2023
    registration_date = models.DateTimeField(auto_now_add=True)
    last_updated = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('center', 'exam_class', 'subject', 'exam_year')
        ordering = ['center', 'exam_class', 'subject']

    def __str__(self):
        return f"{self.center.name} - {self.subject.name} ({self.exam_class.name}): {self.registered_candidates} candidates"
