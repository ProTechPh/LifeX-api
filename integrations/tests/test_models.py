"""
Comprehensive tests for integrations app models
"""
import pytest
from datetime import date
from integrations.models import BlockchainRecord
from clinic.models import Visit, QueueEntry, QueueCounter, DoctorProfile


@pytest.mark.unit
@pytest.mark.django_db
class TestBlockchainRecordModel:
    """Test BlockchainRecord model"""
    
    def test_create_blockchain_record(self, patient_factory, doctor_user):
        """Test creating a blockchain record"""
        patient = patient_factory()
        
        # Create doctor profile
        doctor_profile = DoctorProfile.objects.create(
            user=doctor_user,
            specialization='General Medicine'
        )
        
        # Create a queue counter
        counter = QueueCounter.objects.create(
            doctor=doctor_profile,
            date=date.today()
        )
        
        # Create queue entry
        queue_entry = QueueEntry.objects.create(
            patient=patient,
            doctor=doctor_profile,
            queue_number=1
        )
        
        # Create a visit
        visit = Visit.objects.create(
            patient=patient,
            queue_entry=queue_entry,
            doctor=doctor_profile
        )
        
        # Create blockchain record
        record = BlockchainRecord.objects.create(
            visit=visit,
            payload_hash='abc123def456',
            tx_id='0xabc123'
        )
        
        assert record.visit == visit
        assert record.payload_hash == 'abc123def456'
        assert record.tx_id == '0xabc123'
    
    def test_blockchain_record_timestamps(self, patient_factory, doctor_user):
        """Test blockchain record has timestamps"""
        patient = patient_factory()
        
        # Create doctor profile
        doctor_profile = DoctorProfile.objects.create(
            user=doctor_user,
            specialization='General Medicine'
        )
        
        # Create required objects
        counter = QueueCounter.objects.create(
            doctor=doctor_profile,
            date=date.today()
        )
        queue_entry = QueueEntry.objects.create(
            patient=patient,
            doctor=doctor_profile,
            queue_number=1
        )
        visit = Visit.objects.create(
            patient=patient,
            queue_entry=queue_entry,
            doctor=doctor_profile
        )
        
        record = BlockchainRecord.objects.create(
            visit=visit,
            payload_hash='test_hash'
        )
        
        assert record.recorded_at is not None
    
    def test_blockchain_record_optional_fields(self, patient_factory, doctor_user):
        """Test blockchain record with optional tx_id field"""
        patient = patient_factory()
        
        # Create doctor profile
        doctor_profile = DoctorProfile.objects.create(
            user=doctor_user,
            specialization='General Medicine'
        )
        
        # Create required objects
        counter = QueueCounter.objects.create(
            doctor=doctor_profile,
            date=date.today()
        )
        queue_entry = QueueEntry.objects.create(
            patient=patient,
            doctor=doctor_profile,
            queue_number=1
        )
        visit = Visit.objects.create(
            patient=patient,
            queue_entry=queue_entry,
            doctor=doctor_profile
        )
        
        # Create record without tx_id
        record = BlockchainRecord.objects.create(
            visit=visit,
            payload_hash='test_hash'
        )
        
        assert record.tx_id is None
