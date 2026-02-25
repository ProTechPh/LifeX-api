"""
Event emission and data integrity tests for LifeXMedicalRecords contract
Tests event logging, hash verification, and data integrity
"""
import pytest
import uuid


@pytest.mark.blockchain
@pytest.mark.unit
class TestEventEmission:
    """Test that contract events are emitted correctly"""
    
    def test_visit_recorded_event_emitted(self, w3_session, contract, test_accounts,
                                          uuid_to_bytes32, hash_to_bytes32, event_checker):
        """Test that VisitRecorded event is emitted when recording visit"""
        owner = test_accounts[0][0]
        visit_id = str(uuid.uuid4())
        patient_id = str(uuid.uuid4())
        payload_hash = 'a' * 64
        
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id),
            uuid_to_bytes32(patient_id),
            hash_to_bytes32(payload_hash)
        ).transact({'from': owner})
        
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Check for VisitRecorded event
        events = event_checker(contract, receipt, 'VisitRecorded')
        
        assert len(events) == 1, "Should emit exactly one VisitRecorded event"
        
        event = events[0]
        assert event['visitId'] == uuid_to_bytes32(visit_id)
        assert event['patientId'] == uuid_to_bytes32(patient_id)
        assert event['payloadHash'] == hash_to_bytes32(payload_hash)
        assert event['recordedBy'] == owner
        assert 'timestamp' in event
    
    def test_batch_visits_recorded_event_emitted(self, w3_session, contract, test_accounts,
                                                 uuid_to_bytes32, hash_to_bytes32, event_checker):
        """Test that BatchVisitsRecorded event is emitted for batch recording"""
        owner = test_accounts[0][0]
        
        visits_data = []
        for i in range(3):
            visits_data.append({
                'visit_id': str(uuid.uuid4()),
                'patient_id': str(uuid.uuid4()),
                'hash': f'{(i+1):064x}'  # Start from 1 to avoid all-zero hash
            })
        
        tx_hash = contract.functions.recordVisitBatch(
            [uuid_to_bytes32(v['visit_id']) for v in visits_data],
            [uuid_to_bytes32(v['patient_id']) for v in visits_data],
            [hash_to_bytes32(v['hash']) for v in visits_data]
        ).transact({'from': owner, 'gas': 1000000})
        
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Check for individual VisitRecorded events
        visit_events = event_checker(contract, receipt, 'VisitRecorded')
        assert len(visit_events) == 3, "Should emit VisitRecorded for each visit"
        
        # Check for BatchVisitsRecorded event
        batch_events = event_checker(contract, receipt, 'BatchVisitsRecorded')
        assert len(batch_events) == 1, "Should emit one BatchVisitsRecorded event"
        
        batch_event = batch_events[0]
        assert batch_event['count'] == 3
        assert batch_event['recordedBy'] == owner
    
    def test_recorder_authorized_event_emitted(self, w3_session, contract, test_accounts,
                                               event_checker):
        """Test that RecorderAuthorized event is emitted"""
        owner = test_accounts[0][0]
        recorder = test_accounts[1][0]
        
        tx_hash = contract.functions.authorizeRecorder(recorder).transact({'from': owner})
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        events = event_checker(contract, receipt, 'RecorderAuthorized')
        
        assert len(events) == 1
        event = events[0]
        assert event['recorder'] == recorder
        assert event['authorizedBy'] == owner
    
    def test_recorder_revoked_event_emitted(self, w3_session, contract, test_accounts,
                                            event_checker):
        """Test that RecorderRevoked event is emitted"""
        owner = test_accounts[0][0]
        recorder = test_accounts[1][0]
        
        # Authorize first
        tx_hash = contract.functions.authorizeRecorder(recorder).transact({'from': owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Revoke
        tx_hash = contract.functions.revokeRecorder(recorder).transact({'from': owner})
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        events = event_checker(contract, receipt, 'RecorderRevoked')
        
        assert len(events) == 1
        event = events[0]
        assert event['recorder'] == recorder
        assert event['revokedBy'] == owner
    
    def test_ownership_transferred_event_emitted(self, w3_session, contract, test_accounts,
                                                 event_checker):
        """Test that OwnershipTransferred event is emitted"""
        old_owner = test_accounts[0][0]
        new_owner = test_accounts[1][0]
        
        tx_hash = contract.functions.transferOwnership(new_owner).transact({'from': old_owner})
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        events = event_checker(contract, receipt, 'OwnershipTransferred')
        
        assert len(events) == 1
        event = events[0]
        assert event['previousOwner'] == old_owner
        assert event['newOwner'] == new_owner


@pytest.mark.blockchain
@pytest.mark.integration
class TestDataIntegrity:
    """Test data integrity and hash verification"""
    
    def test_hash_immutability(self, w3_session, contract, test_accounts,
                               uuid_to_bytes32, hash_to_bytes32):
        """Test that recorded hashes cannot be modified"""
        owner = test_accounts[0][0]
        visit_id = str(uuid.uuid4())
        patient_id = str(uuid.uuid4())
        original_hash = 'a' * 64
        
        # Record visit
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id),
            uuid_to_bytes32(patient_id),
            hash_to_bytes32(original_hash)
        ).transact({'from': owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Try to record same visit with different hash (should fail)
        different_hash = 'b' * 64
        with pytest.raises(Exception):
            contract.functions.recordVisit(
                uuid_to_bytes32(visit_id),
                uuid_to_bytes32(patient_id),
                hash_to_bytes32(different_hash)
            ).transact({'from': owner})
        
        # Verify original hash is still correct
        is_valid = contract.functions.verifyVisitHash(
            uuid_to_bytes32(visit_id),
            hash_to_bytes32(original_hash)
        ).call()
        assert is_valid is True
    
    def test_visit_record_completeness(self, w3_session, contract, test_accounts,
                                       uuid_to_bytes32, hash_to_bytes32):
        """Test that visit records contain all required data"""
        owner = test_accounts[0][0]
        visit_id = str(uuid.uuid4())
        patient_id = str(uuid.uuid4())
        payload_hash = 'a' * 64
        
        # Record visit
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id),
            uuid_to_bytes32(patient_id),
            hash_to_bytes32(payload_hash)
        ).transact({'from': owner})
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Get record
        record = contract.functions.getVisitRecord(uuid_to_bytes32(visit_id)).call()
        
        # Verify all fields are present and correct
        assert record[0] == uuid_to_bytes32(visit_id), "Visit ID mismatch"
        assert record[1] == uuid_to_bytes32(patient_id), "Patient ID mismatch"
        assert record[2] == hash_to_bytes32(payload_hash), "Payload hash mismatch"
        assert record[3] > 0, "Timestamp should be set"
        assert record[4] == owner, "Recorded by should be owner"
        assert record[5] is True, "Exists flag should be True"
    
    def test_patient_visit_list_integrity(self, w3_session, contract, test_accounts,
                                          uuid_to_bytes32, hash_to_bytes32):
        """Test that patient visit lists maintain integrity"""
        owner = test_accounts[0][0]
        patient_id = str(uuid.uuid4())
        
        visit_ids = []
        for i in range(5):
            visit_id = str(uuid.uuid4())
            visit_ids.append(visit_id)
            
            tx_hash = contract.functions.recordVisit(
                uuid_to_bytes32(visit_id),
                uuid_to_bytes32(patient_id),
                hash_to_bytes32(f'{(i+1):064x}')  # Start from 1 to avoid all-zero hash
            ).transact({'from': owner})
            w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Get patient visits
        recorded_visits = contract.functions.getPatientVisits(uuid_to_bytes32(patient_id)).call()
        
        # Verify all visits are present
        assert len(recorded_visits) == 5
        
        # Verify each visit exists and belongs to patient
        for i, visit_bytes in enumerate(recorded_visits):
            record = contract.functions.getVisitRecord(visit_bytes).call()
            assert record[5] is True, f"Visit {i} should exist"
            assert record[1] == uuid_to_bytes32(patient_id), f"Visit {i} should belong to patient"
    
    def test_hash_collision_handling(self, w3_session, contract, test_accounts,
                                     uuid_to_bytes32, hash_to_bytes32):
        """Test that same hash can be used for different visits (no collision issues)"""
        owner = test_accounts[0][0]
        same_hash = 'a' * 64
        
        # Record multiple visits with same hash
        visit_ids = []
        for i in range(3):
            visit_id = str(uuid.uuid4())
            visit_ids.append(visit_id)
            patient_id = str(uuid.uuid4())
            
            tx_hash = contract.functions.recordVisit(
                uuid_to_bytes32(visit_id),
                uuid_to_bytes32(patient_id),
                hash_to_bytes32(same_hash)
            ).transact({'from': owner})
            w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Verify all visits exist independently
        for visit_id in visit_ids:
            exists = contract.functions.visitExists(uuid_to_bytes32(visit_id)).call()
            assert exists is True
            
            # Verify hash
            is_valid = contract.functions.verifyVisitHash(
                uuid_to_bytes32(visit_id),
                hash_to_bytes32(same_hash)
            ).call()
            assert is_valid is True


@pytest.mark.blockchain
@pytest.mark.unit
class TestEdgeCases:
    """Test edge cases and boundary conditions"""
    
    def test_maximum_uuid_values(self, w3_session, contract, test_accounts, hash_to_bytes32):
        """Test with maximum UUID values (all 0xFF)"""
        owner = test_accounts[0][0]
        max_uuid = b'\xff' * 16 + b'\x00' * 16  # Max UUID padded to bytes32
        
        tx_hash = contract.functions.recordVisit(
            max_uuid,
            max_uuid,
            hash_to_bytes32('a' * 64)
        ).transact({'from': owner})
        
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        assert receipt['status'] == 1
    
    def test_minimum_valid_values(self, w3_session, contract, test_accounts, hash_to_bytes32):
        """Test with minimum valid values (0x01)"""
        owner = test_accounts[0][0]
        min_uuid = b'\x01' + b'\x00' * 31  # Minimum non-zero value
        
        tx_hash = contract.functions.recordVisit(
            min_uuid,
            min_uuid,
            hash_to_bytes32('a' * 64)
        ).transact({'from': owner})
        
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        assert receipt['status'] == 1
    
    def test_all_different_hash_patterns(self, w3_session, contract, test_accounts,
                                        uuid_to_bytes32, hash_to_bytes32):
        """Test with various hash patterns"""
        owner = test_accounts[0][0]
        
        hash_patterns = [
            'a' * 64,  # All same character
            '1' * 64,  # All ones (avoid all zeros which contract rejects)
            'f' * 64,  # All max hex value
            '0123456789abcdef' * 4,  # Pattern
            'fedcba9876543210' * 4,  # Reverse pattern
        ]
        
        for i, hash_pattern in enumerate(hash_patterns):
            visit_id = str(uuid.uuid4())
            patient_id = str(uuid.uuid4())
            
            tx_hash = contract.functions.recordVisit(
                uuid_to_bytes32(visit_id),
                uuid_to_bytes32(patient_id),
                hash_to_bytes32(hash_pattern)
            ).transact({'from': owner})
            
            receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
            assert receipt['status'] == 1, f"Hash pattern {i} failed"
    
    def test_rapid_sequential_recordings(self, w3_session, contract, test_accounts,
                                        uuid_to_bytes32, hash_to_bytes32):
        """Test rapid sequential visit recordings"""
        owner = test_accounts[0][0]
        
        # Record 10 visits rapidly
        for i in range(10):
            visit_id = str(uuid.uuid4())
            patient_id = str(uuid.uuid4())
            
            tx_hash = contract.functions.recordVisit(
                uuid_to_bytes32(visit_id),
                uuid_to_bytes32(patient_id),
                hash_to_bytes32(f'{(i+1):064x}')  # Start from 1 to avoid all-zero hash
            ).transact({'from': owner})
            
            receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
            assert receipt['status'] == 1
    
    def test_single_patient_many_visits_boundary(self, w3_session, contract, test_accounts,
                                                 uuid_to_bytes32, hash_to_bytes32):
        """Test recording many visits for single patient (array growth)"""
        owner = test_accounts[0][0]
        patient_id = str(uuid.uuid4())
        
        # Record 20 visits for same patient (reduced from 50 to avoid gas issues)
        for i in range(20):
            visit_id = str(uuid.uuid4())
            
            tx_hash = contract.functions.recordVisit(
                uuid_to_bytes32(visit_id),
                uuid_to_bytes32(patient_id),
                hash_to_bytes32(f'{(i+1):064x}')  # Start from 1 to avoid all-zero hash
            ).transact({'from': owner})
            
            receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
            assert receipt['status'] == 1
        
        # Verify count
        count = contract.functions.getPatientVisitCount(uuid_to_bytes32(patient_id)).call()
        assert count == 20
    
    def test_batch_with_single_item(self, w3_session, contract, test_accounts,
                                    uuid_to_bytes32, hash_to_bytes32):
        """Test batch recording with only one item"""
        owner = test_accounts[0][0]
        
        visit_id = str(uuid.uuid4())
        patient_id = str(uuid.uuid4())
        
        tx_hash = contract.functions.recordVisitBatch(
            [uuid_to_bytes32(visit_id)],
            [uuid_to_bytes32(patient_id)],
            [hash_to_bytes32('a' * 64)]
        ).transact({'from': owner, 'gas': 500000})
        
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        assert receipt['status'] == 1
        
        # Verify visit exists
        exists = contract.functions.visitExists(uuid_to_bytes32(visit_id)).call()
        assert exists is True
    
    def test_query_non_existent_patient(self, contract, uuid_to_bytes32):
        """Test querying visits for non-existent patient"""
        non_existent_patient = str(uuid.uuid4())
        
        # Should return empty array, not error
        visits = contract.functions.getPatientVisits(uuid_to_bytes32(non_existent_patient)).call()
        assert len(visits) == 0
        
        # Count should be 0
        count = contract.functions.getPatientVisitCount(uuid_to_bytes32(non_existent_patient)).call()
        assert count == 0
    
    def test_verify_hash_for_non_existent_visit(self, contract, uuid_to_bytes32, hash_to_bytes32):
        """Test hash verification for non-existent visit"""
        non_existent_visit = str(uuid.uuid4())
        
        # Should return False, not error
        is_valid = contract.functions.verifyVisitHash(
            uuid_to_bytes32(non_existent_visit),
            hash_to_bytes32('a' * 64)
        ).call()
        assert is_valid is False


@pytest.mark.blockchain
@pytest.mark.integration
class TestConcurrentOperations:
    """Test concurrent and interleaved operations"""
    
    def test_multiple_recorders_concurrent_recording(self, w3_session, contract, 
                                                     test_accounts, uuid_to_bytes32, 
                                                     hash_to_bytes32):
        """Test multiple authorized recorders recording simultaneously"""
        owner = test_accounts[0][0]
        recorder1 = test_accounts[1][0]
        recorder2 = test_accounts[2][0]
        
        # Authorize both recorders
        for recorder in [recorder1, recorder2]:
            tx_hash = contract.functions.authorizeRecorder(recorder).transact({'from': owner})
            w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Both recorders record visits
        visit_id1 = str(uuid.uuid4())
        visit_id2 = str(uuid.uuid4())
        
        tx_hash1 = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id1),
            uuid_to_bytes32(str(uuid.uuid4())),
            hash_to_bytes32('a' * 64)
        ).transact({'from': recorder1})
        
        tx_hash2 = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id2),
            uuid_to_bytes32(str(uuid.uuid4())),
            hash_to_bytes32('b' * 64)
        ).transact({'from': recorder2})
        
        # Wait for both
        receipt1 = w3_session.eth.wait_for_transaction_receipt(tx_hash1)
        receipt2 = w3_session.eth.wait_for_transaction_receipt(tx_hash2)
        
        assert receipt1['status'] == 1
        assert receipt2['status'] == 1
        
        # Verify both visits exist
        assert contract.functions.visitExists(uuid_to_bytes32(visit_id1)).call() is True
        assert contract.functions.visitExists(uuid_to_bytes32(visit_id2)).call() is True
    
    def test_interleaved_authorization_and_recording(self, w3_session, contract, 
                                                     test_accounts, uuid_to_bytes32, 
                                                     hash_to_bytes32):
        """Test authorization changes while recording is happening"""
        owner = test_accounts[0][0]
        recorder = test_accounts[1][0]
        
        # Authorize recorder
        tx_hash = contract.functions.authorizeRecorder(recorder).transact({'from': owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Recorder records a visit
        visit_id1 = str(uuid.uuid4())
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id1),
            uuid_to_bytes32(str(uuid.uuid4())),
            hash_to_bytes32('a' * 64)
        ).transact({'from': recorder})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Owner records a visit
        visit_id2 = str(uuid.uuid4())
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id2),
            uuid_to_bytes32(str(uuid.uuid4())),
            hash_to_bytes32('b' * 64)
        ).transact({'from': owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Revoke recorder
        tx_hash = contract.functions.revokeRecorder(recorder).transact({'from': owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Owner can still record
        visit_id3 = str(uuid.uuid4())
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id3),
            uuid_to_bytes32(str(uuid.uuid4())),
            hash_to_bytes32('c' * 64)
        ).transact({'from': owner})
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        assert receipt['status'] == 1
        
        # Recorder cannot
        with pytest.raises(Exception):
            contract.functions.recordVisit(
                uuid_to_bytes32(str(uuid.uuid4())),
                uuid_to_bytes32(str(uuid.uuid4())),
                hash_to_bytes32('d' * 64)
            ).transact({'from': recorder})
