"""
Tests for queue management functionality
"""
import pytest
from django.utils import timezone
from accounts.models import User
from patients.models import Patient
from clinic.models import DoctorProfile, QueueEntry


@pytest.mark.django_db
class TestQueueFlow:
    """Test queue flow functionality"""
    
    def test_queue_add_assigns_number(self, api_client, user_factory, patient_factory):
        """Test adding patient to queue assigns queue number"""
        # Create receptionist
        receptionist = user_factory(role=User.Role.RECEPTIONIST)
        api_client.force_authenticate(user=receptionist)
        
        # Create doctor
        doctor_user = user_factory(username='doc', role=User.Role.DOCTOR)
        doctor = DoctorProfile.objects.create(
            user=doctor_user,
            availability_status=DoctorProfile.Availability.AVAILABLE
        )
        
        # Create patient
        patient = patient_factory()
        
        # Add to queue with doctor
        resp = api_client.post('/queue/add', {
            'patient_id': str(patient.id),
            'doctor_id': str(doctor.id)
        }, format='json')
        
        assert resp.status_code == 201
        entry = QueueEntry.objects.first()
        assert entry.status == QueueEntry.Status.WAITING_NURSE
        assert entry.queue_number == 1
    
    def test_assign_next_from_waiting(self, api_client, user_factory, patient_factory):
        """Test assigning next patient from waiting list"""
        # Create receptionist
        receptionist = user_factory(role=User.Role.RECEPTIONIST)
        api_client.force_authenticate(user=receptionist)
        
        # Create doctor
        doctor_user = user_factory(username='doc', role=User.Role.DOCTOR)
        doctor = DoctorProfile.objects.create(
            user=doctor_user,
            availability_status=DoctorProfile.Availability.AVAILABLE
        )
        
        # Create patient
        patient = patient_factory()
        
        # Create waiting entry
        entry = QueueEntry.objects.create(
            patient=patient,
            status=QueueEntry.Status.WAITING_DOCTOR_ASSIGNMENT,
            assigned_by=receptionist
        )
        
        # Assign next
        resp = api_client.post('/queue/assign-next', {}, format='json')
        
        assert resp.status_code == 200
        entry.refresh_from_db()
        assert entry.status == QueueEntry.Status.WAITING_NURSE
        assert entry.queue_number is not None
