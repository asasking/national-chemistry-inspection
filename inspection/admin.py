from django.contrib import admin
from .models import InspectionCenter, InspectionRoom, Session

@admin.register(InspectionCenter)
class InspectionCenterAdmin(admin.ModelAdmin):
    list_display = ('name', 'location', 'get_rooms_count')
    search_fields = ('name', 'location')
    list_filter = ('location',)
    ordering = ('name',)
    list_per_page = 20

    def get_rooms_count(self, obj):
        return obj.inspectionroom_set.count()
    get_rooms_count.short_description = 'Number of Rooms'

@admin.register(InspectionRoom)
class InspectionRoomAdmin(admin.ModelAdmin):
    list_display = ('name', 'center', 'get_center_location')
    list_filter = ('center',)
    search_fields = ('name', 'center__name')
    ordering = ('center', 'name')
    list_per_page = 20

    def get_center_location(self, obj):
        return obj.center.location
    get_center_location.short_description = 'Center Location'
    get_center_location.admin_order_field = 'center__location'

@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    list_display = ('name', 'subject', 'get_subject_code')
    list_filter = ('subject',)
    search_fields = ('name', 'subject__name')
    ordering = ('subject', 'name')
    list_per_page = 20

    def get_subject_code(self, obj):
        return obj.subject.code
    get_subject_code.short_description = 'Subject Code'
    get_subject_code.admin_order_field = 'subject__code'

    class Media:
        css = {
            'all': ('admin/css/custom.css',)
        }
