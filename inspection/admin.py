from django.contrib import admin
from .models import (
    InspectionCenter, 
    InspectionRoom, 
    Session, 
    InspectionSession,
    InspectionRoomSummaries,
    InspectionCenterSummaries
)

@admin.register(InspectionCenter)
class InspectionCenterAdmin(admin.ModelAdmin):
    list_display = ('name', 'location', 'exam_year', 'exam_class', 'subject', 'get_rooms_count')
    search_fields = ('name', 'location')
    list_filter = ('location', 'exam_year', 'exam_class', 'subject')
    ordering = ('name',)
    list_per_page = 20

    def get_rooms_count(self, obj):
        return obj.inspectionroom_set.count()
    get_rooms_count.short_description = 'Number of Rooms'

@admin.register(InspectionRoom)
class InspectionRoomAdmin(admin.ModelAdmin):
    list_display = ('name', 'center', 'get_center_location')
    list_filter = ('center', 'center__exam_year')
    search_fields = ('name', 'center__name')
    ordering = ('center', 'name')
    list_per_page = 20

    def get_center_location(self, obj):
        return obj.center.location
    get_center_location.short_description = 'Center Location'
    get_center_location.admin_order_field = 'center__location'

@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    list_display = ('name', 'subject', 'code')
    list_filter = ('subject',)
    search_fields = ('name', 'code', 'subject__name')
    ordering = ('subject', 'name')
    list_per_page = 20

@admin.register(InspectionSession)
class InspectionSessionAdmin(admin.ModelAdmin):
    list_display = (
        'inspection_room', 
        'exam_center', 
        'subject',
        'subject_session',
        'exam_year',
        'scripts_counted',
        'present',
        'absent',
        'inspector_initials'
    )
    list_filter = (
        'exam_year',
        'exam_class',
        'isal_present',
        'sitting_plan_present',
        'certificate_of_invigilation_present'
    )
    search_fields = (
        'exam_center__name',
        'subject__name',
        'inspector_initials'
    )
    readonly_fields = ('inspection_date', 'date_modified')
    ordering = ('-inspection_date',)
    list_per_page = 20
    fieldsets = (
        ('Basic Information', {
            'fields': ('inspection_room', 'exam_center', 'subject', 'subject_session', 'exam_year', 'exam_class')
        }),
        ('Envelope Contents', {
            'fields': ('scripts_counted', 'isal_present', 'sitting_plan_present', 'certificate_of_invigilation_present')
        }),
        ('Attendance Information', {
            'fields': ('present', 'absent')
        }),
        ('Inspector Details', {
            'fields': ('inspector_initials',)
        }),
        ('System Fields', {
            'fields': ('inspection_date', 'date_modified'),
            'classes': ('collapse',)
        })
    )

@admin.register(InspectionRoomSummaries)
class InspectionRoomSummariesAdmin(admin.ModelAdmin):
    list_display = (
        'inspection_room',
        'exam_centers_inspected',
        'total_envelopes_received',
        'total_scripts_counted',
        'total_missing_documents'
    )
    readonly_fields = (
        'exam_centers_inspected',
        'total_envelopes_received',
        'total_scripts_counted',
        'exam_sessions_missing_ISAL',
        'exam_sessions_missing_sitting_plan',
        'exam_sessions_missing_certificate_of_invigilation',
        'total_missing_documents'
    )
    list_filter = ('inspection_room__center',)
    search_fields = ('inspection_room__name', 'inspection_room__center__name')
    ordering = ('inspection_room',)
    list_per_page = 20

@admin.register(InspectionCenterSummaries)
class InspectionCenterSummariesAdmin(admin.ModelAdmin):
    list_display = (
        'inspection_center',
        'total_envelopes_received',
        'total_exam_centers_inspected',
        'total_inspection_rooms',
        'total_presentees',
        'total_absentees',
        'total_scripts_counted',
        'total_document_issues'
    )
    readonly_fields = (
        'total_envelopes_received',
        'total_exam_centers_inspected',
        'inspection_session_missing_ISAL',
        'inspection_session_missing_sitting_plan',
        'inspection_session_missing_certificate_of_invigilation',
        'total_document_issues',
        'total_inspection_rooms',
        'total_presentees',
        'total_scripts_counted',
        'total_absentees'
    )
    list_filter = ('inspection_center',)
    search_fields = ('inspection_center__name',)
    ordering = ('inspection_center',)
    list_per_page = 20
