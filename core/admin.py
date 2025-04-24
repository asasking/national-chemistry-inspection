from django.contrib import admin
from django.utils.html import format_html
from .models import ExamClass, Center, Subject, CenterRegistration

@admin.register(ExamClass)
class ExamClassAdmin(admin.ModelAdmin):
    list_display = ('name', 'exam_code')
    search_fields = ('name', 'exam_code')
    ordering = ('name',)
    list_per_page = 20

@admin.register(Center)
class CenterAdmin(admin.ModelAdmin):
    list_display = ('name', 'Center_number', 'get_total_registrations')
    search_fields = ('name', 'Center_number')
    # list_filter = ('centerregistration__exam_class',)
    ordering = ('name',)
    list_per_page = 20

    def get_total_registrations(self, obj):
        total = sum(reg.registered_candidates for reg in obj.registrations.all())
        return format_html('<b>{}</b> candidates', total)
    get_total_registrations.short_description = 'Total Registrations'

@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'get_total_registrations')
    search_fields = ('name', 'code')
    ordering = ('name',)
    list_per_page = 20

    def get_total_registrations(self, obj):
        total = sum(reg.registered_candidates for reg in obj.centerregistration_set.all())
        return format_html('<b>{}</b> candidates', total)
    get_total_registrations.short_description = 'Total Registrations'

@admin.register(CenterRegistration)
class CenterRegistrationAdmin(admin.ModelAdmin):
    list_display = ('center', 'exam_class', 'subject', 
                   'registered_candidates', 'exam_year', 'registration_date', 
                   'last_updated')
    list_filter = ('exam_class', 'subject', 'registration_date')
    search_fields = ('center__name', 'center__Center_number', 
                    'subject__name', 'exam_year')
    date_hierarchy = 'registration_date'
    readonly_fields = ('registration_date', 'last_updated')
    list_per_page = 20

    fieldsets = (
        ('Center Information', {
            'fields': ('center', 'exam_class', 'exam_year')
        }),
        ('Subject Details', {
            'fields': ('subject', 'registered_candidates')
        }),
        ('Timestamps', {
            'fields': ('registration_date', 'last_updated'),
            'classes': ('collapse',)
        }),
    )

    def get_readonly_fields(self, request, obj=None):
        if obj:  # Editing an existing object
            return self.readonly_fields + ('registration_date',)
        return self.readonly_fields