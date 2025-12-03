from django.shortcuts import render
from django.contrib import messages
from django.urls import reverse
from django.http import HttpResponseRedirect
import csv
from django.views.decorators.http import require_http_methods
from django.db import transaction
from .models import Center, ExamClass, Subject, CenterRegistration
from datetime import datetime


def home(request):

    return render(request, 'home.html')


@require_http_methods(['GET', 'POST'])
def upload_centers_csv(request):
    if request.method == 'POST':
        if 'file' not in request.FILES:
            messages.error(request, 'No file provided')
            return HttpResponseRedirect(reverse('core:upload_centers'))

        # Validate form fields
        exam_class_id = request.POST.get('exam_class')
        subject_id = request.POST.get('subject')
        exam_year = request.POST.get('exam_year')

        if not all([exam_class_id, subject_id, exam_year]):
            messages.error(request, 'Please fill all required fields')
            return HttpResponseRedirect(reverse('core:upload_centers'))

        try:
            exam_class = ExamClass.objects.get(id=exam_class_id)
            subject = Subject.objects.get(id=subject_id)
            exam_year = int(exam_year)
        except (ExamClass.DoesNotExist, Subject.DoesNotExist, ValueError):
            messages.error(request, 'Invalid exam class, subject, or year')
            return HttpResponseRedirect(reverse('core:upload_centers'))

        file = request.FILES['file']
        if not file.name.endswith('.csv'):
            messages.error(request, 'Only CSV files are allowed')
            return HttpResponseRedirect(reverse('core:upload_centers'))

        try:
            reader = csv.DictReader(file.read().decode('utf-8').splitlines())
            created_centers = 0
            updated_centers = 0
            created_registrations = 0
            updated_registrations = 0
            errors = []

            with transaction.atomic():  # Use transaction to ensure data consistency
                for row in reader:
                    name = row.get('name')
                    center_number = row.get('Center_number')
                    registered_candidates = row.get('registered_candidates')

                    # Validate required fields
                    if not all([name, center_number, registered_candidates]):
                        errors.append(f"Missing required fields in row: {row}")
                        continue

                    try:
                        registered_candidates = int(registered_candidates)
                        if registered_candidates < 0:
                            raise ValueError("Registered candidates must be positive")

                        # Create or update center
                        center, center_created = Center.objects.get_or_create(
                            Center_number=center_number,
                            defaults={'name': name}
                        )
                        
                        if center_created:
                            created_centers += 1
                        else:
                            center.name = name
                            center.save()
                            updated_centers += 1

                        # Create or update registration
                        registration, reg_created = CenterRegistration.objects.get_or_create(
                            center=center,
                            exam_class=exam_class,
                            subject=subject,
                            exam_year=exam_year,
                            defaults={'registered_candidates': registered_candidates}
                        )

                        if reg_created:
                            created_registrations += 1
                        else:
                            registration.registered_candidates = registered_candidates
                            registration.save()
                            updated_registrations += 1

                    except ValueError as ve:
                        errors.append(f"Error in row {row}: {str(ve)}")
                    except Exception as e:
                        errors.append(f"Error processing row {row}: {str(e)}")

            if errors:
                messages.warning(request, f'Upload completed with {len(errors)} errors')
            
            success_message = (
                f'Successfully processed: \n'
                f'- {created_centers} new centers and {updated_centers} updated centers\n'
                f'- {created_registrations} new registrations and {updated_registrations} updated registrations'
            )
            messages.success(request, success_message)
            return HttpResponseRedirect(reverse('core:upload_centers'))

        except Exception as e:
            messages.error(request, f'Error processing file: {str(e)}')
            return HttpResponseRedirect(reverse('core:upload_centers'))

    # GET request - display the upload form
    context = {
        'title': 'Upload Centers and Registrations',
        'centers_count': Center.objects.count(),
        'exam_classes': ExamClass.objects.all(),
        'subjects': Subject.objects.all(),
        'default_year': datetime.now().year
    }
    return render(request, 'upload_centers.html', context)



# In this code, we have added error handling for missing required fields and exceptions during the processing of each row.



# here registration endpoints will be handled to match the registration details for the specific center and the specific subject
# and the specific exam session



