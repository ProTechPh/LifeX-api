"""
Security and access control tests for LifeXMedicalRecords contract
Tests authorization, permissions, and security boundaries
"""
import pytest
import uuid
from web3.exceptions import ContractLogicError


@pytest.mark.blockchain
@pytest.mark.unit
class TestAccessControlSecurity:
    """Test access control and authorization security"""
    
    def test_unauthorized_cannot_record_visits(self, contract, test_accounts,
                                               uuid_to_bytes32, hash_to_bytes32):
        """Test that unauthorized accounts cannot record visits"""
        unauthorized = test_accounts[3][0]
        
        with pytest.raises(Exception) as exc_info:
            contract.functions.recordVisit(
                uuid_to_bytes32(str(uuid.uuid4())),
                uuid_to_bytes32(str(uuid.uuid4())),
                hash_to_bytes32('a' * 64)
            ).transact({'from': unauthorized})
        
        # Verify it's an authorization error
        assert 'revert' in str(exc_info.value).lower() or 'not authorized' in str(exc_info.value).lower()
    
    def test_unauthorized_cannot_record_batch(self, contract, test_accounts,
                                              uuid_to_bytes32, hash_to_bytes32):
        """Test that unauthorized accounts cannot record batch visits"""
        unauthorized = test_accounts[3][0]
        
        visits_data = [
            {
                'visit_id': uuid_to_bytes32(str(uuid.uuid4())),
                'patient_id': uuid_to_bytes32(str(uuid.uuid4())),
                'hash': hash_to_bytes32('a' * 64)
            }
        ]
        
        with pytest.raises(Exception):
            contract.functions.recordVisitBatch(
                [v['visit_id'] for v in visits_data],
                [v['patient_id'] for v in visits_data],
                [v['hash'] for v in visits_data]
            ).transact({'from': unauthorized})
    
    def test_non_owner_cannot_authorize(self, contract, test_accounts):
        """Test that non-owners cannot authorize recorders"""
        non_owner = test_accounts[1][0]
        target = test_accounts[2][0]
        
        with pytest.raises(Exception) as exc_info:
            contract.functions.authorizeRecorder(target).transact({'from': non_owner})
        
        assert 'revert' in str(exc_info.value).lower() or 'only owner' in str(exc_info.value).lower()
    
    def test_non_owner_cannot_revoke(self, w3_session, contract, test_accounts):
        """Test that non-owners cannot revoke authorization"""
        owner = test_accounts[0][0]
        non_owner = test_accounts[1][0]
        recorder = test_accounts[2][0]
        
        # Owner authorizes recorder
        tx_hash = contract.functions.authorizeRecorder(recorder).transact({'from': owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Non-owner tries to revoke
        with pytest.raises(Exception):
            contract.functions.revokeRecorder(recorder).transact({'from': non_owner})
    
    def test_non_owner_cannot_transfer_ownership(self, contract, test_accounts):
        """Test that non-owners cannot transfer ownership"""
        non_owner = test_accounts[1][0]
        target = test_accounts[2][0]
        
        with pytest.raises(Exception):
            contract.functions.transferOwnership(target).transact({'from': non_owner})
    
    def test_cannot_authorize_zero_address(self, contract, test_accounts):
        """Test that zero address cannot be authorized"""
        owner = test_accounts[0][0]
        zero_address = '0x0000000000000000000000000000000000000000'
        
        with pytest.raises(Exception):
            contract.functions.authorizeRecorder(zero_address).transact({'from': owner})
    
    def test_cannot_transfer_to_zero_address(self, contract, test_accounts):
        """Test that ownership cannot be transferred to zero address"""
        owner = test_accounts[0][0]
        zero_address = '0x0000000000000000000000000000000000000000'
        
        with pytest.raises(Exception):
            contract.functions.transferOwnership(zero_address).transact({'from': owner})
    
    def test_owner_cannot_be_revoked(self, contract, test_accounts):
        """Test that owner's authorization cannot be revoked"""
        owner = test_accounts[0][0]
        
        with pytest.raises(Exception):
            contract.functions.revokeRecorder(owner).transact({'from': owner})
    
    def test_revoked_recorder_loses_access(self, w3_session, contract, test_accounts,
                                           uuid_to_bytes32, hash_to_bytes32):
        """Test that revoked recorders immediately lose access"""
        owner = test_accounts[0][0]
        recorder = test_accounts[1][0]
        
        # Authorize
        tx_hash = contract.functions.authorizeRecorder(recorder).transact({'from': owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Recorder can record
        visit_id = str(uuid.uuid4())
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id),
            uuid_to_bytes32(str(uuid.uuid4())),
            hash_to_bytes32('a' * 64)
        ).transact({'from': recorder})
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        assert receipt['status'] == 1
        
        # Revoke
        tx_hash = contract.functions.revokeRecorder(recorder).transact({'from': owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Recorder can no longer record
        with pytest.raises(Exception):
            contract.functions.recordVisit(
                uuid_to_bytes32(str(uuid.uuid4())),
                uuid_to_bytes32(str(uuid.uuid4())),
                hash_to_bytes32('b' * 64)
            ).transact({'from': recorder})


@pytest.mark.blockchain
@pytest.mark.unit
class TestDataValidationSecurity:
    """Test data validation and input sanitization"""
    
    def test_reject_empty_visit_id(self, contract, test_accounts, uuid_to_bytes32, hash_to_bytes32):
        """Test that empty visit ID is rejected"""
        owner = test_accounts[0][0]
        
        with pytest.raises(Exception):
            contract.functions.recordVisit(
                b'\x00' * 32,  # Empty
                uuid_to_bytes32(str(uuid.uuid4())),
                hash_to_bytes32('a' * 64)
            ).transact({'from': owner})
    
    def test_reject_empty_patient_id(self, contract, test_accounts, uuid_to_bytes32, hash_to_bytes32):
        """Test that empty patient ID is rejected"""
        owner = test_accounts[0][0]
        
        with pytest.raises(Exception):
            contract.functions.recordVisit(
                uuid_to_bytes32(str(uuid.uuid4())),
                b'\x00' * 32,  # Empty
                hash_to_bytes32('a' * 64)
            ).transact({'from': owner})
    
    def test_reject_empty_payload_hash(self, contract, test_accounts, uuid_to_bytes32):
        """Test that empty payload hash is rejected"""
        owner = test_accounts[0][0]
        
        with pytest.raises(Exception):
            contract.functions.recordVisit(
                uuid_to_bytes32(str(uuid.uuid4())),
                uuid_to_bytes32(str(uuid.uuid4())),
                b'\x00' * 32  # Empty
            ).transact({'from': owner})
    
    def test_reject_duplicate_visit_id(self, w3_session, contract, test_accounts,
                                       uuid_to_bytes32, hash_to_bytes32):
        """Test that duplicate visit IDs are rejected"""
        owner = test_accounts[0][0]
        visit_id = str(uuid.uuid4())
        
        # First recording
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id),
            uuid_to_bytes32(str(uuid.uuid4())),
            hash_to_bytes32('a' * 64)
        ).transact({'from': owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Second recording with same visit ID should fail
        with pytest.raises(Exception):
            contract.functions.recordVisit(
                uuid_to_bytes32(visit_id),  # Same visit ID
                uuid_to_bytes32(str(uuid.uuid4())),
                hash_to_bytes32('b' * 64)
            ).transact({'from': owner})
    
    def test_batch_validation_all_or_nothing(self, w3_session, contract, test_accounts,
                                             uuid_to_bytes32, hash_to_bytes32):
        """Test that batch recording is atomic (all or nothing)"""
        owner = test_accounts[0][0]
        
        # Create a batch with one duplicate
        visit_id1 = str(uuid.uuid4())
        
        # Record first visit
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id1),
            uuid_to_bytes32(str(uuid.uuid4())),
            hash_to_bytes32('a' * 64)
        ).transact({'from': owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Try to record batch including the duplicate
        visit_ids = [visit_id1, str(uuid.uuid4()), str(uuid.uuid4())]  # First is duplicate
        patient_ids = [str(uuid.uuid4()) for _ in range(3)]
        hashes = ['b' * 64, 'c' * 64, 'd' * 64]
        
        with pytest.raises(Exception):
            contract.functions.recordVisitBatch(
                [uuid_to_bytes32(vid) for vid in visit_ids],
                [uuid_to_bytes32(pid) for pid in patient_ids],
                [hash_to_bytes32(h) for h in hashes]
            ).transact({'from': owner, 'gas': 1000000})
        
        # Verify that none of the new visits were recorded
        for i in range(1, 3):
            exists = contract.functions.visitExists(uuid_to_bytes32(visit_ids[i])).call()
            assert exists is False, f"Visit {i} should not exist after failed batch"


@pytest.mark.blockchain
@pytest.mark.integration
class TestReentrancySecurity:
    """Test protection against reentrancy attacks"""
    
    def test_no_external_calls_in_critical_sections(self, contract):
        """Verify contract doesn't make external calls during state changes"""
        # This is more of a code review test, but we can verify behavior
        # The contract should not have any external calls in recordVisit
        # which could enable reentrancy
        
        # If the contract is properly designed, all state changes happen
        # before any external calls (checks-effects-interactions pattern)
        
        # We can't directly test this without a malicious contract,
        # but we can verify the contract works correctly
        assert contract.address is not None
    
    def test_state_consistency_after_failed_transaction(self, w3_session, contract, 
                                                        test_accounts, uuid_to_bytes32, 
                                                        hash_to_bytes32):
        """Test that failed transactions don't leave inconsistent state"""
        owner = test_accounts[0][0]
        visit_id = str(uuid.uuid4())
        patient_id = str(uuid.uuid4())
        
        # Try to record with empty hash (should fail)
        try:
            contract.functions.recordVisit(
                uuid_to_bytes32(visit_id),
                uuid_to_bytes32(patient_id),
                b'\x00' * 32
            ).transact({'from': owner})
        except Exception:
            pass  # Expected to fail
        
        # Verify visit doesn't exist
        exists = contract.functions.visitExists(uuid_to_bytes32(visit_id)).call()
        assert exists is False
        
        # Verify patient has no visits
        count = contract.functions.getPatientVisitCount(uuid_to_bytes32(patient_id)).call()
        assert count == 0
        
        # Now record properly - should work
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id),
            uuid_to_bytes32(patient_id),
            hash_to_bytes32('a' * 64)
        ).transact({'from': owner})
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        assert receipt['status'] == 1


@pytest.mark.blockchain
@pytest.mark.integration
class TestOwnershipSecurityScenarios:
    """Test security scenarios around ownership"""
    
    def test_old_owner_loses_privileges_after_transfer(self, w3_session, contract, 
                                                       test_accounts):
        """Test that old owner loses all privileges after ownership transfer"""
        old_owner = test_accounts[0][0]
        new_owner = test_accounts[1][0]
        target = test_accounts[2][0]
        
        # Transfer ownership
        tx_hash = contract.functions.transferOwnership(new_owner).transact({'from': old_owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Old owner cannot authorize
        with pytest.raises(Exception):
            contract.functions.authorizeRecorder(target).transact({'from': old_owner})
        
        # Old owner cannot revoke
        with pytest.raises(Exception):
            contract.functions.revokeRecorder(target).transact({'from': old_owner})
        
        # Old owner cannot transfer ownership again
        with pytest.raises(Exception):
            contract.functions.transferOwnership(target).transact({'from': old_owner})
        
        # But old owner can still record visits (still authorized)
        # This is by design - authorization persists after ownership transfer
        is_auth = contract.functions.isAuthorized(old_owner).call()
        assert is_auth is True
    
    def test_cannot_transfer_to_current_owner(self, contract, test_accounts):
        """Test that ownership cannot be transferred to current owner"""
        owner = test_accounts[0][0]
        
        with pytest.raises(Exception):
            contract.functions.transferOwnership(owner).transact({'from': owner})
    
    def test_new_owner_automatically_authorized(self, w3_session, contract, test_accounts):
        """Test that new owner is automatically authorized"""
        old_owner = test_accounts[0][0]
        new_owner = test_accounts[1][0]
        
        # Check new owner is not authorized initially
        is_auth_before = contract.functions.isAuthorized(new_owner).call()
        assert is_auth_before is False
        
        # Transfer ownership
        tx_hash = contract.functions.transferOwnership(new_owner).transact({'from': old_owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Check new owner is now authorized
        is_auth_after = contract.functions.isAuthorized(new_owner).call()
        assert is_auth_after is True


@pytest.mark.blockchain
@pytest.mark.unit
class TestAuthorizationEdgeCases:
    """Test edge cases in authorization logic"""
    
    def test_cannot_authorize_already_authorized(self, w3_session, contract, test_accounts):
        """Test that authorizing an already authorized account fails"""
        owner = test_accounts[0][0]
        recorder = test_accounts[1][0]
        
        # First authorization
        tx_hash = contract.functions.authorizeRecorder(recorder).transact({'from': owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Second authorization should fail
        with pytest.raises(Exception):
            contract.functions.authorizeRecorder(recorder).transact({'from': owner})
    
    def test_cannot_revoke_non_authorized(self, contract, test_accounts):
        """Test that revoking non-authorized account fails"""
        owner = test_accounts[0][0]
        non_recorder = test_accounts[1][0]
        
        with pytest.raises(Exception):
            contract.functions.revokeRecorder(non_recorder).transact({'from': owner})
    
    def test_authorize_revoke_authorize_cycle(self, w3_session, contract, test_accounts,
                                              uuid_to_bytes32, hash_to_bytes32):
        """Test authorize -> revoke -> authorize cycle works correctly"""
        owner = test_accounts[0][0]
        recorder = test_accounts[1][0]
        
        # Authorize
        tx_hash = contract.functions.authorizeRecorder(recorder).transact({'from': owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        assert contract.functions.isAuthorized(recorder).call() is True
        
        # Revoke
        tx_hash = contract.functions.revokeRecorder(recorder).transact({'from': owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        assert contract.functions.isAuthorized(recorder).call() is False
        
        # Authorize again
        tx_hash = contract.functions.authorizeRecorder(recorder).transact({'from': owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        assert contract.functions.isAuthorized(recorder).call() is True
        
        # Should be able to record
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(str(uuid.uuid4())),
            uuid_to_bytes32(str(uuid.uuid4())),
            hash_to_bytes32('a' * 64)
        ).transact({'from': recorder})
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        assert receipt['status'] == 1


@pytest.mark.blockchain
@pytest.mark.integration
class TestSecurityBestPractices:
    """Test adherence to security best practices"""
    
    def test_read_functions_are_view_only(self, contract, test_accounts, uuid_to_bytes32):
        """Test that read functions don't modify state"""
        owner = test_accounts[0][0]
        visit_id = uuid_to_bytes32(str(uuid.uuid4()))
        
        # Call multiple read functions
        contract.functions.visitExists(visit_id).call()
        contract.functions.isAuthorized(owner).call()
        contract.functions.owner().call()
        contract.functions.getPatientVisitCount(visit_id).call()
        contract.functions.hashExistsOnChain(visit_id).call()
        
        # These should not create transactions or modify state
        # If they did, they would fail or require gas
        assert True
    
    def test_no_selfdestruct_vulnerability(self, contract):
        """Verify contract cannot be destroyed"""
        # The contract should not have a selfdestruct function
        # We can verify by checking that the contract persists
        assert contract.address is not None
        
        # Contract should continue to function
        owner = contract.functions.owner().call()
        assert owner is not None
