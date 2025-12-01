from django.test import TestCase, Client, RequestFactory
from django.urls import reverse
from pairing.models import PairingSession
from inspection.models import InspectionCenter, Session
from core.models import CenterRegistration, ExamClass, Subject, Center
from pairing.views import create_or_update_pairing_session
import json

class PairingViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.factory = RequestFactory()
        
        # Setup basic data
        self.subject = Subject.objects.create(name="Chemistry", code=1)
        self.exam_class = ExamClass.objects.create(name="Form 4", exam_code="CSEE")
        self.center = Center.objects.create(name="Test Center", Center_number="S1000")
        
        self.inspection_center = InspectionCenter.objects.create(
            name="Main Hall",
            location="Block A",
            exam_year=2025,
            exam_class=self.exam_class,
            subject=self.subject
        )
        
        self.center_registration = CenterRegistration.objects.create(
            center=self.center,
            exam_class=self.exam_class,
            subject=self.subject,
            exam_year=2025,
            registered_candidates=100
        )

    def test_create_pairing_session_list_json(self):
        """Test creating a session with JSON list format"""
        url = reverse('pairing:create_or_update_pairing_session')
        
        envelopes = [
            {"inspection_room": "Room A", "scripts": "10", "envelope_key": "e1"},
            {"inspection_room": "Room B", "scripts": "5", "envelope_key": "e2"}
        ]
        
        data = {
            "inspection_center_id": self.inspection_center.id,
            "center_registration_id": self.center_registration.id,
            "subject_id": self.subject.id,
            "exam_class_id": self.exam_class.id,
            "num_envelopes": 2,
            "envelopes": json.dumps(envelopes)
        }
        
        request = self.factory.post(url, data)
        response = create_or_update_pairing_session(request)
        self.assertEqual(response.status_code, 200)
        
        # Verify DB
        session = PairingSession.objects.first()
        self.assertIsNotNone(session)
        self.assertEqual(session.total_scripts, 15) # 10 + 5
        self.assertEqual(session.envelopes_inspected['envelopes'], envelopes)

    def test_create_pairing_session_dict_json(self):
        """Test creating a session with JSON dict format"""
        url = reverse('pairing:create_or_update_pairing_session')
        
        envelopes_list = [
            {"inspection_room": "Room A", "scripts": "20", "envelope_key": "e1"}
        ]
        envelopes_dict = {"envelopes": envelopes_list}
        
        data = {
            "inspection_center_id": self.inspection_center.id,
            "center_registration_id": self.center_registration.id,
            "subject_id": self.subject.id,
            "exam_class_id": self.exam_class.id,
            "num_envelopes": 1,
            "envelopes": json.dumps(envelopes_dict)
        }
        
        request = self.factory.post(url, data)
        response = create_or_update_pairing_session(request)
        self.assertEqual(response.status_code, 200)
        
        # Verify DB
        session = PairingSession.objects.first()
        self.assertEqual(session.total_scripts, 20)
        self.assertEqual(session.envelopes_inspected['envelopes'], envelopes_list)

    def test_update_pairing_session_partial(self):
        """Test updating a session with partial/invalid script counts"""
        # Create initial session
        session = PairingSession.objects.create(
            exam_center=self.center_registration,
            subject=self.subject,
            exam_class=self.exam_class,
            exam_year=2025,
            inspection_center=self.inspection_center,
            num_envelopes=2,
            total_scripts=0
        )
        
        url = reverse('pairing:create_or_update_pairing_session')
        
        envelopes = [
            {"inspection_room": "Room A", "scripts": "10", "envelope_key": "e1"},
            {"inspection_room": "Room B", "scripts": "", "envelope_key": "e2"}, # Empty scripts
            {"inspection_room": "Room C", "scripts": "invalid", "envelope_key": "e3"} # Invalid scripts
        ]
        
        data = {
            "inspection_center_id": self.inspection_center.id,
            "center_registration_id": self.center_registration.id,
            "subject_id": self.subject.id,
            "exam_class_id": self.exam_class.id,
            "num_envelopes": 3,
            "envelopes": json.dumps(envelopes)
        }
        
        request = self.factory.post(url, data)
        response = create_or_update_pairing_session(request)
        self.assertEqual(response.status_code, 200)
        
        session.refresh_from_db()
        self.assertEqual(session.total_scripts, 10) # Should ignore empty and invalid
