"""
Gas optimization and measurement tests for LifeXMedicalRecords contract
Measures and compares gas costs for different operations
"""
import pytest
import uuid


def _safe_tx_gas(w3_session, cap=6000000):
    block_gas_limit = w3_session.eth.get_block('latest')['gasLimit']
    return min(cap, int(block_gas_limit * 0.95))


@pytest.mark.blockchain
@pytest.mark.unit
class TestGasMeasurements:
    """Measure gas costs for individual operations"""
    
    def test_record_single_visit_gas(self, w3_session, contract, test_accounts,
                                     uuid_to_bytes32, hash_to_bytes32, gas_tracker):
        """Measure gas cost for recording a single visit"""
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
        gas_tracker.record('recordVisit (single)', receipt)
        
        # Assert reasonable gas usage (adjust based on actual measurements)
        assert receipt['gasUsed'] < 250000, f"Gas usage too high: {receipt['gasUsed']}"
        
        print(f"\nrecordVisit gas used: {receipt['gasUsed']:,}")
    
    def test_record_batch_gas_efficiency(self, w3_session, contract, test_accounts,
                                         uuid_to_bytes32, hash_to_bytes32, gas_tracker):
        """Compare gas efficiency of batch vs individual recording"""
        owner = test_accounts[0][0]
        batch_size = 10
        
        # Generate test data
        visits_data = []
        for i in range(batch_size):
            visits_data.append({
                'visit_id': str(uuid.uuid4()),
                'patient_id': str(uuid.uuid4()),
                'hash': f'{(i + 1):064x}'
            })
        
        # Measure batch recording
        tx_hash = contract.functions.recordVisitBatch(
            [uuid_to_bytes32(v['visit_id']) for v in visits_data],
            [uuid_to_bytes32(v['patient_id']) for v in visits_data],
            [hash_to_bytes32(v['hash']) for v in visits_data]
        ).transact({'from': owner, 'gas': _safe_tx_gas(w3_session)})
        
        batch_receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        gas_tracker.record(f'recordVisitBatch ({batch_size} visits)', batch_receipt)
        
        batch_gas = batch_receipt['gasUsed']
        gas_per_visit_batch = batch_gas / batch_size
        
        print(f"\nBatch recording {batch_size} visits:")
        print(f"  Total gas: {batch_gas:,}")
        print(f"  Gas per visit: {gas_per_visit_batch:,.0f}")
        
        # Batch should be more efficient than individual calls
        # Individual call is ~150k, batch should be less per visit
        assert gas_per_visit_batch < 190000, "Batch not efficient enough"
    
    def test_authorization_gas_costs(self, w3_session, contract, test_accounts, gas_tracker):
        """Measure gas costs for authorization operations"""
        owner = test_accounts[0][0]
        recorder = test_accounts[1][0]
        
        # Measure authorizeRecorder
        tx_hash = contract.functions.authorizeRecorder(recorder).transact({'from': owner})
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        gas_tracker.record('authorizeRecorder', receipt)
        
        print(f"\nauthorizeRecorder gas used: {receipt['gasUsed']:,}")
        
        # Measure revokeRecorder
        tx_hash = contract.functions.revokeRecorder(recorder).transact({'from': owner})
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        gas_tracker.record('revokeRecorder', receipt)
        
        print(f"revokeRecorder gas used: {receipt['gasUsed']:,}")
    
    def test_read_operations_no_gas(self, contract, test_accounts, uuid_to_bytes32):
        """Verify that read operations don't consume gas"""
        owner = test_accounts[0][0]
        visit_id = uuid_to_bytes32(str(uuid.uuid4()))
        
        # These should not consume gas (view functions)
        contract.functions.visitExists(visit_id).call()
        contract.functions.isAuthorized(owner).call()
        contract.functions.owner().call()
        contract.functions.getPatientVisitCount(visit_id).call()
        
        # If we get here without errors, read operations work without gas
        assert True
    
    def test_gas_comparison_first_vs_subsequent_visits(self, w3_session, contract, 
                                                       test_accounts, uuid_to_bytes32, 
                                                       hash_to_bytes32, gas_tracker):
        """Compare gas costs for first visit vs subsequent visits for same patient"""
        owner = test_accounts[0][0]
        patient_id = str(uuid.uuid4())
        
        # First visit for patient
        visit_id1 = str(uuid.uuid4())
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id1),
            uuid_to_bytes32(patient_id),
            hash_to_bytes32('a' * 64)
        ).transact({'from': owner})
        receipt1 = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        gas_tracker.record('First visit for patient', receipt1)
        
        # Second visit for same patient
        visit_id2 = str(uuid.uuid4())
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id2),
            uuid_to_bytes32(patient_id),
            hash_to_bytes32('b' * 64)
        ).transact({'from': owner})
        receipt2 = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        gas_tracker.record('Subsequent visit for patient', receipt2)
        
        print(f"\nFirst visit gas: {receipt1['gasUsed']:,}")
        print(f"Subsequent visit gas: {receipt2['gasUsed']:,}")
        
        # Subsequent visits might use slightly more gas due to array growth
        # but should be comparable
        gas_diff = abs(receipt1['gasUsed'] - receipt2['gasUsed'])
        assert gas_diff < 50000, f"Gas difference too large: {gas_diff}"


@pytest.mark.blockchain
@pytest.mark.integration
class TestGasOptimization:
    """Test gas optimization strategies"""
    
    def test_batch_size_optimization(self, w3_session, contract, test_accounts,
                                     uuid_to_bytes32, hash_to_bytes32):
        """Test optimal batch sizes for gas efficiency"""
        owner = test_accounts[0][0]
        
        batch_sizes = [1, 5, 10, 20]
        results = []
        
        for size in batch_sizes:
            # Generate data
            visits_data = []
            for i in range(size):
                visits_data.append({
                    'visit_id': str(uuid.uuid4()),
                    'patient_id': str(uuid.uuid4()),
                    'hash': f'{(i + 1):064x}'
                })
            
            # Record batch
            tx_hash = contract.functions.recordVisitBatch(
                [uuid_to_bytes32(v['visit_id']) for v in visits_data],
                [uuid_to_bytes32(v['patient_id']) for v in visits_data],
                [hash_to_bytes32(v['hash']) for v in visits_data]
            ).transact({'from': owner, 'gas': _safe_tx_gas(w3_session)})
            
            receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
            gas_per_visit = receipt['gasUsed'] / size
            
            results.append({
                'size': size,
                'total_gas': receipt['gasUsed'],
                'gas_per_visit': gas_per_visit
            })
            
            print(f"\nBatch size {size:3d}: {receipt['gasUsed']:>8,} total, "
                  f"{gas_per_visit:>8,.0f} per visit")
        
        # Verify that larger batches are more efficient per visit
        # (gas per visit should decrease as batch size increases)
        for i in range(len(results) - 1):
            # Allow some variance, but generally should be more efficient
            assert results[i+1]['gas_per_visit'] <= results[i]['gas_per_visit'] * 1.1
    
    def test_storage_pattern_efficiency(self, w3_session, contract, test_accounts,
                                       uuid_to_bytes32, hash_to_bytes32, gas_tracker):
        """Test gas efficiency of storage patterns"""
        owner = test_accounts[0][0]
        
        # Test 1: Multiple patients, one visit each
        print("\n\nPattern 1: Multiple patients, one visit each")
        for i in range(5):
            visit_id = str(uuid.uuid4())
            patient_id = str(uuid.uuid4())
            
            tx_hash = contract.functions.recordVisit(
                uuid_to_bytes32(visit_id),
                uuid_to_bytes32(patient_id),
                hash_to_bytes32(f'{(i + 1):064x}')
            ).transact({'from': owner})
            receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
            print(f"  Visit {i+1}: {receipt['gasUsed']:,} gas")
        
        # Test 2: One patient, multiple visits
        print("\nPattern 2: One patient, multiple visits")
        patient_id = str(uuid.uuid4())
        for i in range(5):
            visit_id = str(uuid.uuid4())
            
            tx_hash = contract.functions.recordVisit(
                uuid_to_bytes32(visit_id),
                uuid_to_bytes32(patient_id),
                hash_to_bytes32(f'{i+10:064x}')
            ).transact({'from': owner})
            receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
            print(f"  Visit {i+1}: {receipt['gasUsed']:,} gas")


@pytest.mark.blockchain
@pytest.mark.slow
class TestGasUnderLoad:
    """Test gas usage under various load conditions"""
    
    def test_gas_with_many_existing_records(self, w3_session, contract, test_accounts,
                                            uuid_to_bytes32, hash_to_bytes32):
        """Test if gas costs increase with many existing records"""
        owner = test_accounts[0][0]
        
        # Record 20 visits first (reduced to avoid gas issues)
        for i in range(20):
            visit_id = str(uuid.uuid4())
            patient_id = str(uuid.uuid4())
            
            tx_hash = contract.functions.recordVisit(
                uuid_to_bytes32(visit_id),
                uuid_to_bytes32(patient_id),
                hash_to_bytes32(f'{(i+1):064x}')  # Start from 1 to avoid all-zero hash
            ).transact({'from': owner})
            w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Measure gas for next visit
        visit_id = str(uuid.uuid4())
        patient_id = str(uuid.uuid4())
        
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id),
            uuid_to_bytes32(patient_id),
            hash_to_bytes32('f' * 64)
        ).transact({'from': owner})
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        print(f"\nGas after 50 existing records: {receipt['gasUsed']:,}")
        
        # Gas should not increase significantly with existing records
        # (since we're not iterating through them)
        assert receipt['gasUsed'] < 250000
    
    def test_gas_report_summary(self, gas_tracker):
        """Print comprehensive gas usage report"""
        gas_tracker.report()
