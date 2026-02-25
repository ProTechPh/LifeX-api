"""
Unit tests for LifeXMedicalRecords smart contract functions
Tests each contract function in isolation with various scenarios
"""
import pytest
import uuid
from web3.exceptions import ContractLogicError


@pytest.mark.blockchain
@pytest.mark.unit
class TestContractDeployment:
    """Test contract deployment and initialization"""
    
    def test_contract_deploys_successfully(self, contract):
        """Test that contract deploys without errors"""
        assert contract.address is not None
        assert len(contract.address) == 42  # Ethereum address length
    
    def test_owner_set_correctly(self, contract, test_accounts):
        """Test that deployer is set as owner"""
        owner = contract.functions.owner().call()
        assert owner == test_accounts[0][0]
    
    def test_owner_is_authorized(self, contract, test_accounts):
        """Test that owner is automatically authorized"""
        owner = test_accounts[0][0]
        is_authorized = contract.functions.isAuthorized(owner).call()
        assert is_authorized is True


@pytest.mark.blockchain
@pytest.mark.unit
class TestAuthorizationFunctions:
    """Test access control and authorization functions"""
    
    def test_is_authorized_for_owner(self, contract, test_accounts):
        """Test isAuthorized returns True for owner"""
        owner = test_accounts[0][0]
        result = contract.functions.isAuthorized(owner).call()
        assert result is True
    
    def test_is_authorized_for_unauthorized_account(self, contract, test_accounts):
        """Test isAuthorized returns False for non-authorized account"""
        unauthorized = test_accounts[3][0]
        result = contract.functions.isAuthorized(unauthorized).call()
        assert result is False
    
    def test_authorize_recorder_by_owner(self, w3_session, contract, test_accounts):
        """Test that owner can authorize a recorder"""
        owner = test_accounts[0][0]
        new_recorder = test_accounts[1][0]
        
        # Authorize
        tx_hash = contract.functions.authorizeRecorder(new_recorder).transact({'from': owner})
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        assert receipt['status'] == 1
        
        # Verify authorization
        is_auth = contract.functions.isAuthorized(new_recorder).call()
        assert is_auth is True
    
    def test_authorize_recorder_by_non_owner_fails(self, contract, test_accounts):
        """Test that non-owner cannot authorize recorders"""
        non_owner = test_accounts[1][0]
        new_recorder = test_accounts[2][0]
        
        with pytest.raises(Exception):  # Should revert
            contract.functions.authorizeRecorder(new_recorder).transact({'from': non_owner})
    
    def test_authorize_already_authorized_fails(self, w3_session, contract, test_accounts):
        """Test that authorizing an already authorized account fails"""
        owner = test_accounts[0][0]
        recorder = test_accounts[1][0]
        
        # First authorization
        tx_hash = contract.functions.authorizeRecorder(recorder).transact({'from': owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Second authorization should fail
        with pytest.raises(Exception):
            contract.functions.authorizeRecorder(recorder).transact({'from': owner})
    
    def test_revoke_recorder_by_owner(self, w3_session, contract, test_accounts):
        """Test that owner can revoke authorization"""
        owner = test_accounts[0][0]
        recorder = test_accounts[1][0]
        
        # Authorize first
        tx_hash = contract.functions.authorizeRecorder(recorder).transact({'from': owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Revoke
        tx_hash = contract.functions.revokeRecorder(recorder).transact({'from': owner})
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        assert receipt['status'] == 1
        
        # Verify revocation
        is_auth = contract.functions.isAuthorized(recorder).call()
        assert is_auth is False
    
    def test_revoke_non_authorized_fails(self, contract, test_accounts):
        """Test that revoking non-authorized account fails"""
        owner = test_accounts[0][0]
        non_recorder = test_accounts[1][0]
        
        with pytest.raises(Exception):
            contract.functions.revokeRecorder(non_recorder).transact({'from': owner})
    
    def test_cannot_revoke_owner(self, contract, test_accounts):
        """Test that owner cannot be revoked"""
        owner = test_accounts[0][0]
        
        with pytest.raises(Exception):
            contract.functions.revokeRecorder(owner).transact({'from': owner})
    
    def test_transfer_ownership(self, w3_session, contract, test_accounts):
        """Test ownership transfer"""
        old_owner = test_accounts[0][0]
        new_owner = test_accounts[1][0]
        
        # Transfer ownership
        tx_hash = contract.functions.transferOwnership(new_owner).transact({'from': old_owner})
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        assert receipt['status'] == 1
        
        # Verify new owner
        current_owner = contract.functions.owner().call()
        assert current_owner == new_owner
        
        # Verify new owner is authorized
        is_auth = contract.functions.isAuthorized(new_owner).call()
        assert is_auth is True
    
    def test_transfer_ownership_by_non_owner_fails(self, contract, test_accounts):
        """Test that non-owner cannot transfer ownership"""
        non_owner = test_accounts[1][0]
        new_owner = test_accounts[2][0]
        
        with pytest.raises(Exception):
            contract.functions.transferOwnership(new_owner).transact({'from': non_owner})


@pytest.mark.blockchain
@pytest.mark.unit
class TestRecordVisit:
    """Test recordVisit function"""
    
    def test_record_visit_success(self, w3_session, contract, test_accounts, 
                                   uuid_to_bytes32, hash_to_bytes32):
        """Test successful visit recording"""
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
        assert receipt['status'] == 1
        
        # Verify visit exists
        exists = contract.functions.visitExists(uuid_to_bytes32(visit_id)).call()
        assert exists is True
    
    def test_record_visit_by_unauthorized_fails(self, contract, test_accounts,
                                                 uuid_to_bytes32, hash_to_bytes32):
        """Test that unauthorized account cannot record visits"""
        unauthorized = test_accounts[3][0]
        visit_id = str(uuid.uuid4())
        patient_id = str(uuid.uuid4())
        payload_hash = 'a' * 64
        
        with pytest.raises(Exception):
            contract.functions.recordVisit(
                uuid_to_bytes32(visit_id),
                uuid_to_bytes32(patient_id),
                hash_to_bytes32(payload_hash)
            ).transact({'from': unauthorized})
    
    def test_record_visit_with_empty_visit_id_fails(self, contract, test_accounts,
                                                     uuid_to_bytes32, hash_to_bytes32):
        """Test that empty visit ID is rejected"""
        owner = test_accounts[0][0]
        patient_id = str(uuid.uuid4())
        payload_hash = 'a' * 64
        
        with pytest.raises(Exception):
            contract.functions.recordVisit(
                b'\x00' * 32,  # Empty visit ID
                uuid_to_bytes32(patient_id),
                hash_to_bytes32(payload_hash)
            ).transact({'from': owner})
    
    def test_record_visit_with_empty_patient_id_fails(self, contract, test_accounts,
                                                       uuid_to_bytes32, hash_to_bytes32):
        """Test that empty patient ID is rejected"""
        owner = test_accounts[0][0]
        visit_id = str(uuid.uuid4())
        payload_hash = 'a' * 64
        
        with pytest.raises(Exception):
            contract.functions.recordVisit(
                uuid_to_bytes32(visit_id),
                b'\x00' * 32,  # Empty patient ID
                hash_to_bytes32(payload_hash)
            ).transact({'from': owner})
    
    def test_record_visit_with_empty_hash_fails(self, contract, test_accounts,
                                                 uuid_to_bytes32):
        """Test that empty payload hash is rejected"""
        owner = test_accounts[0][0]
        visit_id = str(uuid.uuid4())
        patient_id = str(uuid.uuid4())
        
        with pytest.raises(Exception):
            contract.functions.recordVisit(
                uuid_to_bytes32(visit_id),
                uuid_to_bytes32(patient_id),
                b'\x00' * 32  # Empty hash
            ).transact({'from': owner})
    
    def test_record_duplicate_visit_fails(self, w3_session, contract, test_accounts,
                                          uuid_to_bytes32, hash_to_bytes32):
        """Test that recording same visit twice fails"""
        owner = test_accounts[0][0]
        visit_id = str(uuid.uuid4())
        patient_id = str(uuid.uuid4())
        payload_hash = 'a' * 64
        
        # First recording
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id),
            uuid_to_bytes32(patient_id),
            hash_to_bytes32(payload_hash)
        ).transact({'from': owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Second recording should fail
        with pytest.raises(Exception):
            contract.functions.recordVisit(
                uuid_to_bytes32(visit_id),
                uuid_to_bytes32(patient_id),
                hash_to_bytes32(payload_hash)
            ).transact({'from': owner})


@pytest.mark.blockchain
@pytest.mark.unit
class TestRecordVisitBatch:
    """Test recordVisitBatch function"""
    
    def test_record_batch_success(self, w3_session, contract, test_accounts,
                                   uuid_to_bytes32, hash_to_bytes32):
        """Test successful batch recording"""
        owner = test_accounts[0][0]
        
        # Generate batch data
        visit_ids = [str(uuid.uuid4()) for _ in range(3)]
        patient_ids = [str(uuid.uuid4()) for _ in range(3)]
        hashes = ['a' * 64, 'b' * 64, 'c' * 64]
        
        # Record batch
        tx_hash = contract.functions.recordVisitBatch(
            [uuid_to_bytes32(vid) for vid in visit_ids],
            [uuid_to_bytes32(pid) for pid in patient_ids],
            [hash_to_bytes32(h) for h in hashes]
        ).transact({'from': owner, 'gas': 1000000})
        
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        assert receipt['status'] == 1
        
        # Verify all visits exist
        for visit_id in visit_ids:
            exists = contract.functions.visitExists(uuid_to_bytes32(visit_id)).call()
            assert exists is True
    
    def test_record_batch_mismatched_arrays_fails(self, contract, test_accounts,
                                                   uuid_to_bytes32, hash_to_bytes32):
        """Test that mismatched array lengths are rejected"""
        owner = test_accounts[0][0]
        
        visit_ids = [uuid_to_bytes32(str(uuid.uuid4())) for _ in range(3)]
        patient_ids = [uuid_to_bytes32(str(uuid.uuid4())) for _ in range(2)]  # Different length
        hashes = [hash_to_bytes32('a' * 64) for _ in range(3)]
        
        with pytest.raises(Exception):
            contract.functions.recordVisitBatch(
                visit_ids, patient_ids, hashes
            ).transact({'from': owner})
    
    def test_record_batch_empty_fails(self, contract, test_accounts):
        """Test that empty batch is rejected"""
        owner = test_accounts[0][0]
        
        with pytest.raises(Exception):
            contract.functions.recordVisitBatch([], [], []).transact({'from': owner})
    
    def test_record_batch_too_large_fails(self, contract, test_accounts,
                                          uuid_to_bytes32, hash_to_bytes32):
        """Test that batch larger than 100 is rejected"""
        owner = test_accounts[0][0]
        
        # Generate 101 items
        visit_ids = [uuid_to_bytes32(str(uuid.uuid4())) for _ in range(101)]
        patient_ids = [uuid_to_bytes32(str(uuid.uuid4())) for _ in range(101)]
        hashes = [hash_to_bytes32('a' * 64) for _ in range(101)]
        
        with pytest.raises(Exception):
            contract.functions.recordVisitBatch(
                visit_ids, patient_ids, hashes
            ).transact({'from': owner, 'gas': 10000000})


@pytest.mark.blockchain
@pytest.mark.unit
class TestGetVisitRecord:
    """Test getVisitRecord function"""
    
    def test_get_existing_visit_record(self, w3_session, contract, test_accounts,
                                       uuid_to_bytes32, hash_to_bytes32):
        """Test retrieving an existing visit record"""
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
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Get record
        record = contract.functions.getVisitRecord(uuid_to_bytes32(visit_id)).call()
        
        # Verify record structure
        assert len(record) == 6  # (visitId, patientId, payloadHash, timestamp, recordedBy, exists)
        assert record[5] is True  # exists flag
        assert record[4] == owner  # recordedBy
        assert record[2].hex() == payload_hash  # payloadHash
    
    def test_get_non_existent_visit_record(self, contract, uuid_to_bytes32):
        """Test retrieving non-existent visit returns exists=False"""
        visit_id = str(uuid.uuid4())
        
        record = contract.functions.getVisitRecord(uuid_to_bytes32(visit_id)).call()
        
        assert record[5] is False  # exists flag should be False


@pytest.mark.blockchain
@pytest.mark.unit
class TestPatientVisitFunctions:
    """Test patient visit query functions"""
    
    def test_get_patient_visits(self, w3_session, contract, test_accounts,
                                uuid_to_bytes32, hash_to_bytes32):
        """Test getting all visit IDs for a patient"""
        owner = test_accounts[0][0]
        patient_id = str(uuid.uuid4())
        
        # Record multiple visits for same patient
        visit_ids = [str(uuid.uuid4()) for _ in range(3)]
        
        for visit_id in visit_ids:
            tx_hash = contract.functions.recordVisit(
                uuid_to_bytes32(visit_id),
                uuid_to_bytes32(patient_id),
                hash_to_bytes32('a' * 64)
            ).transact({'from': owner})
            w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Get patient visits
        visits = contract.functions.getPatientVisits(uuid_to_bytes32(patient_id)).call()
        
        assert len(visits) == 3
    
    def test_get_patient_visit_count(self, w3_session, contract, test_accounts,
                                     uuid_to_bytes32, hash_to_bytes32):
        """Test getting visit count for a patient"""
        owner = test_accounts[0][0]
        patient_id = str(uuid.uuid4())
        
        # Initially should be 0
        count = contract.functions.getPatientVisitCount(uuid_to_bytes32(patient_id)).call()
        assert count == 0
        
        # Record 2 visits
        for i in range(2):
            visit_id = str(uuid.uuid4())
            tx_hash = contract.functions.recordVisit(
                uuid_to_bytes32(visit_id),
                uuid_to_bytes32(patient_id),
                hash_to_bytes32('a' * 64)
            ).transact({'from': owner})
            w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Count should be 2
        count = contract.functions.getPatientVisitCount(uuid_to_bytes32(patient_id)).call()
        assert count == 2


@pytest.mark.blockchain
@pytest.mark.unit
class TestHashVerificationFunctions:
    """Test hash verification functions"""
    
    def test_verify_visit_hash_correct(self, w3_session, contract, test_accounts,
                                       uuid_to_bytes32, hash_to_bytes32):
        """Test verifying correct hash"""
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
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Verify with correct hash
        is_valid = contract.functions.verifyVisitHash(
            uuid_to_bytes32(visit_id),
            hash_to_bytes32(payload_hash)
        ).call()
        
        assert is_valid is True
    
    def test_verify_visit_hash_incorrect(self, w3_session, contract, test_accounts,
                                         uuid_to_bytes32, hash_to_bytes32):
        """Test verifying incorrect hash"""
        owner = test_accounts[0][0]
        visit_id = str(uuid.uuid4())
        patient_id = str(uuid.uuid4())
        payload_hash = 'a' * 64
        wrong_hash = 'b' * 64
        
        # Record visit
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id),
            uuid_to_bytes32(patient_id),
            hash_to_bytes32(payload_hash)
        ).transact({'from': owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Verify with wrong hash
        is_valid = contract.functions.verifyVisitHash(
            uuid_to_bytes32(visit_id),
            hash_to_bytes32(wrong_hash)
        ).call()
        
        assert is_valid is False
    
    def test_hash_exists_on_chain(self, w3_session, contract, test_accounts,
                                  uuid_to_bytes32, hash_to_bytes32):
        """Test checking if hash exists on chain"""
        owner = test_accounts[0][0]
        visit_id = str(uuid.uuid4())
        patient_id = str(uuid.uuid4())
        payload_hash = 'a' * 64
        
        # Initially should not exist
        exists = contract.functions.hashExistsOnChain(hash_to_bytes32(payload_hash)).call()
        assert exists is False
        
        # Record visit
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id),
            uuid_to_bytes32(patient_id),
            hash_to_bytes32(payload_hash)
        ).transact({'from': owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Now should exist
        exists = contract.functions.hashExistsOnChain(hash_to_bytes32(payload_hash)).call()
        assert exists is True
    
    def test_visit_exists(self, w3_session, contract, test_accounts,
                         uuid_to_bytes32, hash_to_bytes32):
        """Test checking if visit exists"""
        owner = test_accounts[0][0]
        visit_id = str(uuid.uuid4())
        patient_id = str(uuid.uuid4())
        payload_hash = 'a' * 64
        
        # Initially should not exist
        exists = contract.functions.visitExists(uuid_to_bytes32(visit_id)).call()
        assert exists is False
        
        # Record visit
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id),
            uuid_to_bytes32(patient_id),
            hash_to_bytes32(payload_hash)
        ).transact({'from': owner})
        w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Now should exist
        exists = contract.functions.visitExists(uuid_to_bytes32(visit_id)).call()
        assert exists is True
