from django.contrib import admin
from .models import Center

@admin.register(Center)
class CenterAdmin(admin.ModelAdmin):
    list_display = ('name', 'Center_number')  # , 'registered_candidates')
    search_fields = ('name', 'Center_number')
    # list_filter = ('registered_candidates',)
    ordering = ('name',)
# the issue for the registered candidates is to be used after the complete system proposal for handling accurate registration filters for a specific subject per center