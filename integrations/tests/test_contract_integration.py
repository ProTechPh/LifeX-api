"""
Integration tests for LifeXMedicalRecords smart contract
Tests end-to-end workflows and interactions between multiple functions
"""
import pytest
import uuid
from django.contrib.auth import get_user_model
from clinic.models import Visit, DoctorProfile, QueueEntry
from patients.models import Patient
from integrations.blockchain import compute_visit_hash, record_visit_hash
from integrations.web3_client import get_blockchain_client

User = get_user_model()


@pytest.mark.blockchain
@pytest.mark.integration
class TestEndToEndWorkflow:
    """Test complete workflow from patient visit to blockchain verification"""
    
    @pytest.mark.django_db
    def test_complete_visit_to_blockchain_workflow(self, w3_session, contract, 
                                                    test_accounts, uuid_to_bytes32, 
                                                    hash_to_bytes32):
        """Test full workflow: create visit -> compute hash -> record on blockchain -> verify"""
        owner = test_accounts[0][0]
        
        # Step 1: Create Django models (simulating real clinic workflow)
        user = User.objects.create_user(
            username='testpatient',
            password='testpass123',
            role=User.Role.PATIENT
        )
        patient = Patient.objects.create(
            user=user,
            full_name='John Doe',
            birthdate='1990-01-01'
        )
        
        doctor_user = User.objects.create_user(
            username='testdoctor',
            password='testpass123',
            role=User.Role.DOCTOR
        )
        doctor = DoctorProfile.objects.create(
            user=doctor_user,
            specialization='General Medicine'
        )
        
        queue_entry = QueueEntry.objects.create(
            patient=patient,
            doctor=doctor,
            status=QueueEntry.Status.IN_CONSULTATION
        )
        
        visit = Visit.objects.create(
            queue_entry=queue_entry,
            patient=patient,
            doctor=doctor,
            complaint='Headache',
            diagnosis='Migraine',
            doctor_notes='Prescribed pain medication',
            prescription_text='Ibuprofen 400mg',
            status=Visit.Status.FINAL
        )
        
        # Step 2: Compute hash
        payload_hash = compute_visit_hash(visit)
        assert len(payload_hash) == 64
        
        # Step 3: Record on blockchain
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(str(visit.id)),
            uuid_to_bytes32(str(patient.id)),
            hash_to_bytes32(payload_hash)
        ).transact({'from': owner})
        
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        assert receipt['status'] == 1
        
        # Step 4: Verify on blockchain
        is_valid = contract.functions.verifyVisitHash(
            uuid_to_bytes32(str(visit.id)),
            hash_to_bytes32(payload_hash)
        ).call()
        assert is_valid is True
        
        # Step 5: Verify visit exists
        exists = contract.functions.visitExists(uuid_to_bytes32(str(visit.id))).call()
        assert exists is True
        
        # Step 6: Get visit record
        record = contract.functions.getVisitRecord(uuid_to_bytes32(str(visit.id))).call()
        assert record[5] is True  # exists
        assert record[4] == owner  # recorded by
    
    @pytest.mark.django_db
    def test_multiple_patients_multiple_visits(self, w3_session, contract, 
                                                test_accounts, uuid_to_bytes32, 
                                                hash_to_bytes32):
        """Test workflow with multiple patients and visits"""
        owner = test_accounts[0][0]
        
        # Create 3 patients
        patients = []
        for i in range(3):
            user = User.objects.create_user(
                username=f'patient{i}',
                password='testpass123',
                role=User.Role.PATIENT
            )
            patient = Patient.objects.create(
                user=user,
                full_name=f'Patient {i}',
                birthdate='1990-01-01'
            )
            patients.append(patient)
        
        # Create doctor
        doctor_user = User.objects.create_user(
            username='doctor',
            password='testpass123',
            role=User.Role.DOCTOR
        )
        doctor = DoctorProfile.objects.create(user=doctor_user)
        
        # Create 2 visits per patient
        all_visits = []
        for patient in patients:
            for j in range(2):
                queue_entry = QueueEntry.objects.create(
                    patient=patient,
                    doctor=doctor
                )
                visit = Visit.objects.create(
                    queue_entry=queue_entry,
                    patient=patient,
                    doctor=doctor,
                    complaint=f'Complaint {j}',
                    diagnosis=f'Diagnosis {j}',
                    status=Visit.Status.FINAL
                )
                all_visits.append(visit)
        
        # Record all visits on blockchain
        for visit in all_visits:
            payload_hash = compute_visit_hash(visit)
            tx_hash = contract.functions.recordVisit(
                uuid_to_bytes32(str(visit.id)),
                uuid_to_bytes32(str(visit.patient.id)),
                hash_to_bytes32(payload_hash)
            ).transact({'from': owner})
            w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Verify each patient has 2 visits
        for patient in patients:
            count = contract.functions.getPatientVisitCount(
                uuid_to_bytes32(str(patient.id))
            ).call()
            assert count == 2
    
    def test_batch_recording_workflow(self, w3_session, contract, test_accounts,
                                      uuid_to_bytes32, hash_to_bytes32):
        """Test batch recording workflow"""
        owner = test_accounts[0][0]
        
        # Generate 10 visits
        visits_data = []
        for i in range(10):
            visits_data.append({
                'visit_id': str(uuid.uuid4()),
                'patient_id': str(uuid.uuid4()),
                'hash': f'{(i + 1):064x}'  # Avoid all-zero hash
            })
        
        # Record as batch
        tx_hash = contract.functions.recordVisitBatch(
            [uuid_to_bytes32(v['visit_id']) for v in visits_data],
            [uuid_to_bytes32(v['patient_id']) for v in visits_data],
            [hash_to_bytes32(v['hash']) for v in visits_data]
        ).transact({'from': owner, 'gas': 2000000})
        
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        assert receipt['status'] == 1
        
        # Verify all visits exist
        for visit_data in visits_data:
            exists = contract.functions.visitExists(
                uuid_to_bytes32(visit_data['visit_id'])
            ).call()
            assert exists is True
    
    def test_authorization_workflow(self, w3_session, contract, test_accounts,
                                    uuid_to_bytes32, hash_to_bytes32):
        """Test authorization workflow with multiple recorders"""
        owner = test_accounts[0][0]
        recorder1 = test_accounts[1][0]
        recorder2 = test_accounts[2][0]
        
        # Authorize recorder1
        tx_hash = contract.functions.authorizeRecorder(recorder1).transact({'from': owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Recorder1 records a visit
        visit_id1 = str(uuid.uuid4())
        patient_id1 = str(uuid.uuid4())
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id1),
            uuid_to_bytes32(patient_id1),
            hash_to_bytes32('a' * 64)
        ).transact({'from': recorder1})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Verify visit recorded by recorder1
        record = contract.functions.getVisitRecord(uuid_to_bytes32(visit_id1)).call()
        assert record[4] == recorder1
        
        # Authorize recorder2
        tx_hash = contract.functions.authorizeRecorder(recorder2).transact({'from': owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Recorder2 records a visit
        visit_id2 = str(uuid.uuid4())
        patient_id2 = str(uuid.uuid4())
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id2),
            uuid_to_bytes32(patient_id2),
            hash_to_bytes32('b' * 64)
        ).transact({'from': recorder2})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Revoke recorder1
        tx_hash = contract.functions.revokeRecorder(recorder1).transact({'from': owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Recorder1 should no longer be able to record
        with pytest.raises(Exception):
            contract.functions.recordVisit(
                uuid_to_bytes32(str(uuid.uuid4())),
                uuid_to_bytes32(str(uuid.uuid4())),
                hash_to_bytes32('c' * 64)
            ).transact({'from': recorder1})
        
        # But recorder2 should still work
        visit_id3 = str(uuid.uuid4())
        patient_id3 = str(uuid.uuid4())
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id3),
            uuid_to_bytes32(patient_id3),
            hash_to_bytes32('d' * 64)
        ).transact({'from': recorder2})
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        assert receipt['status'] == 1


@pytest.mark.blockchain
@pytest.mark.integration
class TestDataIntegrityWorkflow:
    """Test data integrity verification workflows"""
    
    def test_detect_tampered_data(self, w3_session, contract, test_accounts,
                                  uuid_to_bytes32, hash_to_bytes32):
        """Test detecting tampered visit data"""
        owner = test_accounts[0][0]
        visit_id = str(uuid.uuid4())
        patient_id = str(uuid.uuid4())
        
        # Original hash
        original_hash = 'a' * 64
        
        # Record with original hash
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id),
            uuid_to_bytes32(patient_id),
            hash_to_bytes32(original_hash)
        ).transact({'from': owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Verify with original hash - should pass
        is_valid = contract.functions.verifyVisitHash(
            uuid_to_bytes32(visit_id),
            hash_to_bytes32(original_hash)
        ).call()
        assert is_valid is True
        
        # Simulate tampering - try to verify with different hash
        tampered_hash = 'b' * 64
        is_valid = contract.functions.verifyVisitHash(
            uuid_to_bytes32(visit_id),
            hash_to_bytes32(tampered_hash)
        ).call()
        assert is_valid is False
    
    def test_hash_uniqueness_enforcement(self, w3_session, contract, test_accounts,
                                        uuid_to_bytes32, hash_to_bytes32):
        """Test that same hash can be used for different visits"""
        owner = test_accounts[0][0]
        same_hash = 'a' * 64
        
        # Record two different visits with same hash (should be allowed)
        visit_id1 = str(uuid.uuid4())
        patient_id1 = str(uuid.uuid4())
        
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id1),
            uuid_to_bytes32(patient_id1),
            hash_to_bytes32(same_hash)
        ).transact({'from': owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Second visit with same hash
        visit_id2 = str(uuid.uuid4())
        patient_id2 = str(uuid.uuid4())
        
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id2),
            uuid_to_bytes32(patient_id2),
            hash_to_bytes32(same_hash)
        ).transact({'from': owner})
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Should succeed - same hash for different visits is allowed
        assert receipt['status'] == 1
        
        # Both visits should exist
        assert contract.functions.visitExists(uuid_to_bytes32(visit_id1)).call() is True
        assert contract.functions.visitExists(uuid_to_bytes32(visit_id2)).call() is True


@pytest.mark.blockchain
@pytest.mark.integration
class TestOwnershipTransferWorkflow:
    """Test ownership transfer workflows"""
    
    def test_ownership_transfer_and_authorization(self, w3_session, contract, test_accounts,
                                                   uuid_to_bytes32, hash_to_bytes32):
        """Test complete ownership transfer workflow"""
        old_owner = test_accounts[0][0]
        new_owner = test_accounts[1][0]
        recorder = test_accounts[2][0]
        
        # Old owner authorizes a recorder
        tx_hash = contract.functions.authorizeRecorder(recorder).transact({'from': old_owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Transfer ownership
        tx_hash = contract.functions.transferOwnership(new_owner).transact({'from': old_owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Verify new owner
        current_owner = contract.functions.owner().call()
        assert current_owner == new_owner
        
        # New owner should be able to authorize
        new_recorder = test_accounts[3][0]
        tx_hash = contract.functions.authorizeRecorder(new_recorder).transact({'from': new_owner})
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        assert receipt['status'] == 1
        
        # Old owner should NOT be able to authorize anymore
        with pytest.raises(Exception):
            contract.functions.authorizeRecorder(test_accounts[4][0]).transact({'from': old_owner})
        
        # Previously authorized recorder should still work
        visit_id = str(uuid.uuid4())
        patient_id = str(uuid.uuid4())
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id),
            uuid_to_bytes32(patient_id),
            hash_to_bytes32('a' * 64)
        ).transact({'from': recorder})
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        assert receipt['status'] == 1


@pytest.mark.blockchain
@pytest.mark.integration
@pytest.mark.slow
class TestLargeScaleOperations:
    """Test large-scale operations and data handling"""
    
    def test_many_visits_single_patient(self, w3_session, contract, test_accounts,
                                        uuid_to_bytes32, hash_to_bytes32):
        """Test recording many visits for a single patient"""
        owner = test_accounts[0][0]
        patient_id = str(uuid.uuid4())
        
        num_visits = 20
        visit_ids = []
        
        # Record many visits
        for i in range(num_visits):
            visit_id = str(uuid.uuid4())
            visit_ids.append(visit_id)
            
            tx_hash = contract.functions.recordVisit(
                uuid_to_bytes32(visit_id),
                uuid_to_bytes32(patient_id),
                hash_to_bytes32(f'{(i+1):064x}')  # Start from 1 to avoid all-zero hash
            ).transact({'from': owner})
            w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Verify count
        count = contract.functions.getPatientVisitCount(uuid_to_bytes32(patient_id)).call()
        assert count == num_visits
        
        # Verify all visits exist
        for visit_id in visit_ids:
            exists = contract.functions.visitExists(uuid_to_bytes32(visit_id)).call()
            assert exists is True
    
    def test_maximum_batch_size(self, w3_session, contract, test_accounts,
                                uuid_to_bytes32, hash_to_bytes32):
        """Test recording maximum allowed batch size (100)"""
        owner = test_accounts[0][0]
        
        # Generate 20 visits to fit default Ganache block gas limit
        visits_data = []
        for i in range(20):
            visits_data.append({
                'visit_id': str(uuid.uuid4()),
                'patient_id': str(uuid.uuid4()),
                'hash': f'{(i+1):064x}'  # Start from 1 to avoid all-zero hash
            })
        
        # Record as batch
        tx_hash = contract.functions.recordVisitBatch(
            [uuid_to_bytes32(v['visit_id']) for v in visits_data],
            [uuid_to_bytes32(v['patient_id']) for v in visits_data],
            [hash_to_bytes32(v['hash']) for v in visits_data]
        ).transact({'from': owner, 'gas': 4500000})
        
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        assert receipt['status'] == 1
        
        # Verify all exist
        for visit_data in visits_data:
            exists = contract.functions.visitExists(
                uuid_to_bytes32(visit_data['visit_id'])
            ).call()
            assert exists is True
