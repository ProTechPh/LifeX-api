"""
Tests for blockchain integration
"""
from django.test import TestCase
from django.contrib.auth import get_user_model
from clinic.models import Visit, DoctorProfile, QueueEntry
from patients.models import Patient
from integrations.models import BlockchainRecord
from integrations.blockchain import (
    compute_visit_hash,
    record_visit_hash,
    verify_visit_integrity
)
import hashlib
import json

User = get_user_model()


class BlockchainHashingTest(TestCase):
    """Test cryptographic hashing functionality"""
    
    def setUp(self):
        # Create test user and patient
        self.user = User.objects.create_user(
            username='testpatient',
            password='testpass123',
            role=User.Role.PATIENT
        )
        self.patient = Patient.objects.create(
            user=self.user,
            full_name='John Doe',
            birthdate='1990-01-01'
        )
        
        # Create doctor
        self.doctor_user = User.objects.create_user(
            username='testdoctor',
            password='testpass123',
            role=User.Role.DOCTOR
        )
        self.doctor = DoctorProfile.objects.create(
            user=self.doctor_user,
            specialization='General Medicine'
        )
        
        # Create queue entry
        self.queue_entry = QueueEntry.objects.create(
            patient=self.patient,
            doctor=self.doctor,
            status=QueueEntry.Status.IN_CONSULTATION
        )
        
        # Create visit
        self.visit = Visit.objects.create(
            queue_entry=self.queue_entry,
            patient=self.patient,
            doctor=self.doctor,
            complaint='Headache',
            diagnosis='Migraine',
            doctor_notes='Prescribed pain medication',
            prescription_text='Ibuprofen 400mg',
            status=Visit.Status.FINAL
        )
    
    def test_compute_visit_hash(self):
        """Test that hash is computed correctly"""
        hash1 = compute_visit_hash(self.visit)
        
        # Hash should be 64 characters (SHA-256 hex)
        self.assertEqual(len(hash1), 64)
        
        # Hash should be deterministic
        hash2 = compute_visit_hash(self.visit)
        self.assertEqual(hash1, hash2)
    
    def test_hash_changes_with_data(self):
        """Test that hash changes when data changes"""
        hash1 = compute_visit_hash(self.visit)
        
        # Modify visit
        self.visit.diagnosis = 'Tension Headache'
        hash2 = compute_visit_hash(self.visit)
        
        # Hashes should be different
        self.assertNotEqual(hash1, hash2)
    
    def test_record_visit_hash(self):
        """Test recording visit hash to database"""
        record = record_visit_hash(self.visit, submit_to_blockchain=False)
        
        # Record should be created
        self.assertIsNotNone(record)
        self.assertEqual(record.visit, self.visit)
        self.assertEqual(len(record.payload_hash), 64)
        self.assertIsNone(record.tx_id)
    
    def test_record_visit_hash_idempotent(self):
        """Test that recording same visit twice doesn't create duplicates"""
        record1 = record_visit_hash(self.visit, submit_to_blockchain=False)
        record2 = record_visit_hash(self.visit, submit_to_blockchain=False)
        
        # Should be same record
        self.assertEqual(record1.id, record2.id)
        
        # Should only be one record
        count = BlockchainRecord.objects.filter(visit=self.visit).count()
        self.assertEqual(count, 1)
    
    def test_verify_visit_integrity_valid(self):
        """Test verifying integrity of unmodified visit"""
        record_visit_hash(self.visit, submit_to_blockchain=False)
        
        result = verify_visit_integrity(self.visit)
        
        self.assertTrue(result['local_hash_exists'])
        self.assertTrue(result['is_valid'])
        self.assertIsNone(result['error'])
    
    def test_verify_visit_integrity_tampered(self):
        """Test detecting tampered visit data"""
        # Record original hash
        record = record_visit_hash(self.visit, submit_to_blockchain=False)
        original_hash = record.payload_hash
        
        # Tamper with visit data
        self.visit.diagnosis = 'Modified Diagnosis'
        self.visit.save()
        
        # Verify should detect tampering
        result = verify_visit_integrity(self.visit)
        
        self.assertTrue(result['local_hash_exists'])
        self.assertFalse(result['is_valid'])
        self.assertIsNotNone(result['error'])
        self.assertIn("doesn't match", result['error'])
    
    def test_canonical_payload_structure(self):
        """Test that canonical payload has expected structure"""
        from integrations.blockchain import canonical_visit_payload
        
        payload = canonical_visit_payload(self.visit)
        
        # Check required fields
        self.assertIn('id', payload)
        self.assertIn('patient_id', payload)
        self.assertIn('doctor_id', payload)
        self.assertIn('complaint', payload)
        self.assertIn('diagnosis', payload)
        self.assertIn('status', payload)
        
        # Check values
        self.assertEqual(payload['complaint'], 'Headache')
        self.assertEqual(payload['diagnosis'], 'Migraine')
        self.assertEqual(payload['status'], Visit.Status.FINAL)


class BlockchainRecordModelTest(TestCase):
    """Test BlockchainRecord model"""
    
    def setUp(self):
        # Create minimal test data
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123',
            role=User.Role.PATIENT
        )
        self.patient = Patient.objects.create(
            user=self.user,
            full_name='Jane Smith',
            birthdate='1985-05-15'
        )
        self.doctor_user = User.objects.create_user(
            username='doctor',
            password='testpass123',
            role=User.Role.DOCTOR
        )
        self.doctor = DoctorProfile.objects.create(
            user=self.doctor_user
        )
        self.queue_entry = QueueEntry.objects.create(
            patient=self.patient,
            doctor=self.doctor
        )
        self.visit = Visit.objects.create(
            queue_entry=self.queue_entry,
            patient=self.patient,
            doctor=self.doctor,
            status=Visit.Status.FINAL
        )
    
    def test_create_blockchain_record(self):
        """Test creating blockchain record"""
        record = BlockchainRecord.objects.create(
            visit=self.visit,
            payload_hash='a' * 64
        )
        
        self.assertEqual(record.visit, self.visit)
        self.assertEqual(record.payload_hash, 'a' * 64)
        self.assertIsNone(record.tx_id)
        self.assertIsNotNone(record.recorded_at)
    
    def test_one_to_one_relationship(self):
        """Test that only one record per visit is allowed"""
        BlockchainRecord.objects.create(
            visit=self.visit,
            payload_hash='a' * 64
        )
        
        # Attempting to create another should raise error
        with self.assertRaises(Exception):
            BlockchainRecord.objects.create(
                visit=self.visit,
                payload_hash='b' * 64
            )
    
    def test_update_tx_id(self):
        """Test updating transaction ID"""
        record = BlockchainRecord.objects.create(
            visit=self.visit,
            payload_hash='a' * 64
        )
        
        # Update with transaction ID
        record.tx_id = '0xabc123def456'
        record.save()
        
        # Verify update
        updated = BlockchainRecord.objects.get(visit=self.visit)
        self.assertEqual(updated.tx_id, '0xabc123def456')


class BlockchainIntegrationTest(TestCase):
    """Integration tests for blockchain functionality"""
    
    def setUp(self):
        # Create complete test scenario
        self.user = User.objects.create_user(
            username='patient1',
            password='testpass123',
            role=User.Role.PATIENT
        )
        self.patient = Patient.objects.create(
            user=self.user,
            full_name='Alice Johnson',
            birthdate='1992-03-20'
        )
        self.doctor_user = User.objects.create_user(
            username='doctor1',
            password='testpass123',
            role=User.Role.DOCTOR
        )
        self.doctor = DoctorProfile.objects.create(
            user=self.doctor_user,
            specialization='Cardiology'
        )
        self.queue_entry = QueueEntry.objects.create(
            patient=self.patient,
            doctor=self.doctor
        )
        self.visit = Visit.objects.create(
            queue_entry=self.queue_entry,
            patient=self.patient,
            doctor=self.doctor,
            complaint='Chest pain',
            diagnosis='Angina',
            doctor_notes='ECG performed',
            prescription_text='Nitroglycerin',
            status=Visit.Status.FINAL
        )
    
    def test_full_workflow(self):
        """Test complete workflow from hash to verification"""
        # Step 1: Record hash
        record = record_visit_hash(self.visit, submit_to_blockchain=False)
        self.assertIsNotNone(record)
        
        # Step 2: Verify integrity (before blockchain)
        result = verify_visit_integrity(self.visit)
        self.assertTrue(result['is_valid'])
        self.assertFalse(result['blockchain_exists'])
        
        # Step 3: Simulate blockchain submission
        record.tx_id = '0xtest123'
        record.save()
        
        # Step 4: Verify record exists
        db_record = BlockchainRecord.objects.get(visit=self.visit)
        self.assertEqual(db_record.tx_id, '0xtest123')
    
    def test_multiple_visits_same_patient(self):
        """Test handling multiple visits for same patient"""
        # Create second visit
        queue_entry2 = QueueEntry.objects.create(
            patient=self.patient,
            doctor=self.doctor
        )
        visit2 = Visit.objects.create(
            queue_entry=queue_entry2,
            patient=self.patient,
            doctor=self.doctor,
            complaint='Follow-up',
            diagnosis='Stable',
            status=Visit.Status.FINAL
        )
        
        # Record both
        record1 = record_visit_hash(self.visit, submit_to_blockchain=False)
        record2 = record_visit_hash(visit2, submit_to_blockchain=False)
        
        # Should have different hashes
        self.assertNotEqual(record1.payload_hash, record2.payload_hash)
        
        # Should have 2 records
        count = BlockchainRecord.objects.filter(
            visit__patient=self.patient
        ).count()
        self.assertEqual(count, 2)


# Run tests with:
# python manage.py test integrations.tests.test_blockchain
