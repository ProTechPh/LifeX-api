"""
Tests for visit finalization functionality
"""
import pytest
from django.utils import timezone
from accounts.models import User
from patients.models import Patient
from clinic.models import DoctorProfile, QueueEntry, Visit
from integrations.models import BlockchainRecord


@pytest.mark.django_db
class TestVisitFinalize:
    """Test visit finalization"""
    
    def test_finalize_creates_blockchain_record(self, api_client, user_factory, patient_factory):
        """Test that finalizing a visit creates a blockchain record"""
        # Create doctor
        doctor_user = user_factory(username='doc', role=User.Role.DOCTOR)
        doctor = DoctorProfile.objects.create(user=doctor_user)
        
        # Create patient
        patient = patient_factory()
        
        # Create queue entry
        entry = QueueEntry.objects.create(
            patient=patient,
            doctor=doctor,
            status=QueueEntry.Status.READY_FOR_DOCTOR,
            assigned_by=doctor_user,
        )
        
        # Authenticate as doctor
        api_client.force_authenticate(user=doctor_user)
        
        # Start visit
        start_resp = api_client.post('/doctor/visits/start', {
            'queue_id': str(entry.id)
        }, format='json')
        assert start_resp.status_code == 200
        visit_id = start_resp.data['id']
        
        # Finalize visit
        finalize_resp = api_client.post(
            f'/doctor/visits/{visit_id}/finalize',
            {},
            format='json'
        )
        assert finalize_resp.status_code == 200
        assert BlockchainRecord.objects.count() == 1
