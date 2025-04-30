from django.shortcuts import render
from django.contrib import messages
from django.urls import reverse
from django.http import HttpResponseRedirect
import csv
from django.views.decorators.http import require_http_methods
from .models import Center


def home(request):
    return render(request, 'home.html')




@require_http_methods(['GET', 'POST'])
def upload_centers_csv(request):
    if request.method == 'POST':
        if 'file' not in request.FILES:
            messages.error(request, 'No file provided')
            return HttpResponseRedirect(reverse('core:upload_centers'))

        file = request.FILES['file']
        if not file.name.endswith('.csv'):
            messages.error(request, 'Only CSV files are allowed')
            return HttpResponseRedirect(reverse('core:upload_centers'))

        try:
            reader = csv.DictReader(file.read().decode('utf-8').splitlines())
            created_centers = 0
            updated_centers = 0
            errors = []

            for row in reader:
                name = row.get('name')
                center_number = row.get('Center_number')
                # registered_candidates = row.get('registered_candidates', 0)

                if not name or not center_number:
                    errors.append(f"Missing required fields in row: {row}")
                    continue

                try:
                    center, created = Center.objects.get_or_create(
                        Center_number=center_number,
                        defaults={
                            'name': name,
                            # 'registered_candidates': registered_candidates
                        }
                    )
                    if created:
                        created_centers += 1
                    else:
                        center.name = name
                        # center.registered_candidates = registered_candidates
                        center.save()
                        updated_centers += 1
                except Exception as e:
                    errors.append(f"Error processing row {row}: {str(e)}")

            if errors:
                messages.warning(request, f'Upload completed with {len(errors)} errors')
            messages.success(
                request,
                f'Successfully uploaded {created_centers} new centers and updated {updated_centers} existing centers'
            )
            return HttpResponseRedirect(reverse('core:upload_centers'))

        except Exception as e:
            messages.error(request, f'Error processing file: {str(e)}')
            return HttpResponseRedirect(reverse('core:upload_centers'))

    # GET request - display the upload form
    context = {
        'title': 'Upload Centers CSV',
        'centers_count': Center.objects.count()
    }
    return render(request, 'upload_centers.html', context)



# In this code, we have added error handling for missing required fields and exceptions during the processing of each row.



# here registration endpoints will be handled to match the registration details for the specific center and the specific subject
# and the specific exam session