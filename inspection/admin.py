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

@admin.register(InspectionRoomSummaries)
class InspectionRoomSummariesAdmin(admin.ModelAdmin):
    list_display = (
        'inspection_room',
        'exam_centers_inspected',
        'total_envelopes_received',
        'total_scripts_counted',
        'get_documents_issues'
    )
    list_filter = ('inspection_room__center',)
    search_fields = ('inspection_room__name', 'inspection_room__center__name')
    ordering = ('inspection_room',)
    list_per_page = 20

    def get_documents_issues(self, obj):
        return obj.exam_sessions_missing_ISAL + obj.exam_sessions_missing_sitting_plan + obj.exam_sessions_missing_certificate_of_invigilation
    get_documents_issues.short_description = 'Total Document Issues'

@admin.register(InspectionCenterSummaries)
class InspectionCenterSummariesAdmin(admin.ModelAdmin):
    list_display = (
        'inspection_center',
        'total_envelopes_received',
        'total_exam_centers_inspected',
        'total_document_issues',
        'total_inspection_rooms'
    )
    list_filter = ('inspection_center',)
    search_fields = ('inspection_center__name',)
    ordering = ('inspection_center',)
    list_per_page = 20
