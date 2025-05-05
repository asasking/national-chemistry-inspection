from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.db.models import Count, Sum, Q
from .models import InspectionSession, InspectionRoomSummaries, InspectionCenterSummaries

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
        ).select_related('subject_session')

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

        # Handle theory sessions
        theory_summaries = {}
        practical_total = 0

        for session in room_sessions:
            if session.subject_session:
                session_type = session.subject_session.name.lower()
                if 'theory' in session_type:
                    # Handle theory sessions individually
                    session_code = session.subject_session.code
                    if session_code not in theory_summaries:
                        theory_summaries[session_code] = {
                            'scripts_counted': 0,
                            'session_name': session.subject_session.name
                        }
                    theory_summaries[session_code]['scripts_counted'] += session.scripts_counted
                elif 'practical' in session_type:
                    # Sum all practical sessions together
                    practical_total += session.scripts_counted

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
        room_summary.theory_session_summaries = theory_summaries
        room_summary.total_practical_scripts_counted = practical_total

        room_summary.save()

@receiver([post_save, post_delete], sender=InspectionSession)
def update_inspection_center_summaries(sender, instance, **kwargs):
    """
    Signal to update InspectionCenterSummaries when an InspectionSession is saved or deleted
    """
    if instance.inspection_room and instance.inspection_room.center:
        inspection_center = instance.inspection_room.center
        
        # Get or create summary for this inspection center
        center_summary, created = InspectionCenterSummaries.objects.get_or_create(
            inspection_center=inspection_center
        )

        # Get all inspection sessions for rooms in this center
        center_sessions = InspectionSession.objects.filter(
            inspection_room__center=inspection_center
        ).select_related('subject_session')

        # Calculate distinct exam centers inspected
        total_exam_centers = center_sessions.values('exam_center').distinct().count()

        # Calculate total envelopes (same as total sessions)
        total_envelopes = center_sessions.count()

        # Calculate attendance totals
        attendance_totals = center_sessions.aggregate(
            total_present=Sum('present'),
            total_absent=Sum('absent'),
            total_scripts=Sum('scripts_counted')
        )

        # Calculate missing documents counts
        missing_docs = center_sessions.aggregate(
            missing_isal=Count('id', filter=Q(isal_present=False)),
            missing_sitting_plan=Count('id', filter=Q(sitting_plan_present=False)),
            missing_certificate=Count('id', filter=Q(certificate_of_invigilation_present=False))
        )

        # Handle theory and practical sessions
        theory_summaries = {}
        practical_total = 0

        for session in center_sessions:
            if session.subject_session:
                session_type = session.subject_session.name.lower()
                if 'theory' in session_type:
                    # Handle theory sessions individually
                    session_code = session.subject_session.code
                    if session_code not in theory_summaries:
                        theory_summaries[session_code] = {
                            'scripts_counted': 0,
                            'session_name': session.subject_session.name
                        }
                    theory_summaries[session_code]['scripts_counted'] += session.scripts_counted
                elif 'practical' in session_type:
                    # Sum all practical sessions together
                    practical_total += session.scripts_counted

        # Count total inspection rooms
        total_rooms = inspection_center.inspectionroom_set.count()

        # Update the summary object
        center_summary.total_exam_centers_inspected = total_exam_centers
        center_summary.total_envelopes_received = total_envelopes
        center_summary.total_presentees = attendance_totals['total_present'] or 0
        center_summary.total_absentees = attendance_totals['total_absent'] or 0
        center_summary.total_scripts_counted = attendance_totals['total_scripts'] or 0
        
        # Update missing documents counts
        center_summary.inspection_session_missing_ISAL = missing_docs['missing_isal']
        center_summary.inspection_session_missing_sitting_plan = missing_docs['missing_sitting_plan']
        center_summary.inspection_session_missing_certificate_of_invigilation = missing_docs['missing_certificate']
        
        # Calculate total document issues
        center_summary.total_document_issues = (
            missing_docs['missing_isal'] +
            missing_docs['missing_sitting_plan'] +
            missing_docs['missing_certificate']
        )
        
        # Update total inspection rooms
        center_summary.total_inspection_rooms = total_rooms
        center_summary.theory_session_summaries = theory_summaries
        center_summary.total_practical_scripts_counted = practical_total

        center_summary.save()

@receiver([post_save, post_delete], sender=InspectionSession)
def update_all_summaries(sender, instance, **kwargs):
    """
    Combined signal handler to ensure both summaries are updated atomically
    """
    if instance.inspection_room:
        update_inspection_room_summaries(sender, instance, **kwargs)
        update_inspection_center_summaries(sender, instance, **kwargs)