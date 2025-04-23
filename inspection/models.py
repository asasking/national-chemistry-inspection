from django.db import models

# Create your models here.


class InspectionCenter(models.Model):

    name = models.CharField(max_length=100, unique=True)
    location = models.CharField(max_length=255)
class InspectionRoom(models.Model):
    name = models.CharField(max_length=100, unique=True)
    center = models.ForeignKey(InspectionCenter, on_delete=models.CASCADE)

    def __str__(self):
        return self.name
    

class Subject(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.IntegerField(unique=True)

    def __str__(self):
        return self.name
    
    class Meta:
        ordering = ['name'] 
        unique_together = ('name', 'code')
    
class Session(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        unique_together = ('subject', 'name')