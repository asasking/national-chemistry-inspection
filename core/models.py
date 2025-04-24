from django.db import models

# Create your models here.
class ExamClass(models.Model):
    name = models.CharField(max_length=50, unique=True)  # e.g., "Form 4", "Form 6"
    exam_code = models.CharField(max_length=10, unique=True)  # e.g., "CSEE", "ACSEE"
    


class Center(models.Model):
    name = models.CharField(max_length=100)
    Center_number = models.CharField(max_length=100, unique=True)
    # registered_candidates = models.IntegerField(default=0)

    def __str__(self):
        return self.name
    
    unique_together = ('name', 'Center_number')
    class Meta:
        ordering = ['name']