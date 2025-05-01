from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.db.models import Count, Sum, Q
from .models import InspectionSession, InspectionRoomSummaries

@receiver([post_save, post_delete], sender=InspectionSession)
def update_inspection_room_summaries(sender, instance, **kwargs):
    """
    Signal to update InspectionRoomSummaries when an InspectionSession is saved or deleted
    """
    if instance.inspection_room:
        # Get or create summary for this inspection room
        room_summary, created = InspectionRoomSummaries.objects.get_or_create(
            inspection_room=instance.inspection_room
        )

        # Get all inspection sessions for this room
        room_sessions = InspectionSession.objects.filter(
            inspection_room=instance.inspection_room
        )

        # Calculate distinct exam centers inspected
        exam_centers_count = room_sessions.values('exam_center').distinct().count()

        # Calculate total envelopes (same as total sessions)
        total_envelopes = room_sessions.count()

        # Calculate total scripts counted
        total_scripts = room_sessions.aggregate(Sum('scripts_counted'))['scripts_counted__sum'] or 0

        # Calculate missing documents counts
        missing_isal = room_sessions.filter(isal_present=False).count()
        missing_sitting_plan = room_sessions.filter(sitting_plan_present=False).count()
        missing_certificate = room_sessions.filter(certificate_of_invigilation_present=False).count()

        # Update the summary object
        room_summary.exam_centers_inspected = exam_centers_count
        room_summary.total_envelopes_received = total_envelopes
        room_summary.total_scripts_counted = total_scripts
        room_summary.exam_sessions_missing_ISAL = missing_isal
        room_summary.exam_sessions_missing_sitting_plan = missing_sitting_plan
        room_summary.exam_sessions_missing_certificate_of_invigilation = missing_certificate
        room_summary.total_missing_documents = (
            missing_isal + missing_sitting_plan + missing_certificate
        )

        room_summary.save()