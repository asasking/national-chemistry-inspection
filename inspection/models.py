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
        ordering = ['name']
    unique_together = ('subject', 'name')