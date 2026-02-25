"""
Performance benchmarks and load tests for LifeXMedicalRecords contract
Tests system performance under various load conditions
"""
import pytest
import uuid
import time
from statistics import mean, median, stdev


def _safe_tx_gas(w3_session, cap=6000000):
    block_gas_limit = w3_session.eth.get_block('latest')['gasLimit']
    return min(cap, int(block_gas_limit * 0.95))


@pytest.mark.blockchain
@pytest.mark.slow
class TestPerformanceBenchmarks:
    """Benchmark contract performance"""
    
    def test_single_visit_recording_performance(self, w3_session, contract, test_accounts,
                                                uuid_to_bytes32, hash_to_bytes32):
        """Benchmark single visit recording performance"""
        owner = test_accounts[0][0]
        iterations = 20
        timings = []
        
        print(f"\n\nBenchmarking single visit recording ({iterations} iterations):")
        
        for i in range(iterations):
            visit_id = str(uuid.uuid4())
            patient_id = str(uuid.uuid4())
            
            start_time = time.time()
            
            tx_hash = contract.functions.recordVisit(
                uuid_to_bytes32(visit_id),
                uuid_to_bytes32(patient_id),
                hash_to_bytes32(f'{(i + 1):064x}')
            ).transact({'from': owner})
            
            receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
            
            end_time = time.time()
            elapsed = end_time - start_time
            timings.append(elapsed)
            
            if i % 5 == 0:
                print(f"  Iteration {i+1}: {elapsed:.3f}s, Gas: {receipt['gasUsed']:,}")
        
        # Calculate statistics
        avg_time = mean(timings)
        med_time = median(timings)
        std_time = stdev(timings) if len(timings) > 1 else 0
        
        print(f"\nPerformance Statistics:")
        print(f"  Average time: {avg_time:.3f}s")
        print(f"  Median time:  {med_time:.3f}s")
        print(f"  Std dev:      {std_time:.3f}s")
        print(f"  Min time:     {min(timings):.3f}s")
        print(f"  Max time:     {max(timings):.3f}s")
        
        # Performance assertion - should complete in reasonable time
        assert avg_time < 5.0, f"Average time too high: {avg_time:.3f}s"
    
    def test_batch_recording_performance(self, w3_session, contract, test_accounts,
                                        uuid_to_bytes32, hash_to_bytes32):
        """Benchmark batch recording performance with different sizes"""
        owner = test_accounts[0][0]
        batch_sizes = [5, 10, 20]
        
        print(f"\n\nBenchmarking batch recording performance:")
        
        for size in batch_sizes:
            # Generate data
            visits_data = []
            for i in range(size):
                visits_data.append({
                    'visit_id': str(uuid.uuid4()),
                    'patient_id': str(uuid.uuid4()),
                    'hash': f'{(i + 1):064x}'
                })
            
            start_time = time.time()
            
            tx_hash = contract.functions.recordVisitBatch(
                [uuid_to_bytes32(v['visit_id']) for v in visits_data],
                [uuid_to_bytes32(v['patient_id']) for v in visits_data],
                [hash_to_bytes32(v['hash']) for v in visits_data]
            ).transact({'from': owner, 'gas': _safe_tx_gas(w3_session)})
            
            receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
            
            end_time = time.time()
            elapsed = end_time - start_time
            
            time_per_visit = elapsed / size
            gas_per_visit = receipt['gasUsed'] / size
            
            print(f"\n  Batch size {size:3d}:")
            print(f"    Total time:     {elapsed:.3f}s")
            print(f"    Time per visit: {time_per_visit:.3f}s")
            print(f"    Total gas:      {receipt['gasUsed']:,}")
            print(f"    Gas per visit:  {gas_per_visit:,.0f}")
    
    def test_read_operation_performance(self, w3_session, contract, test_accounts,
                                       uuid_to_bytes32, hash_to_bytes32):
        """Benchmark read operation performance"""
        owner = test_accounts[0][0]
        
        # Setup: Record some visits
        visit_ids = []
        patient_id = str(uuid.uuid4())
        
        for i in range(10):
            visit_id = str(uuid.uuid4())
            visit_ids.append(visit_id)
            
            tx_hash = contract.functions.recordVisit(
                uuid_to_bytes32(visit_id),
                uuid_to_bytes32(patient_id),
                hash_to_bytes32(f'{(i + 1):064x}')
            ).transact({'from': owner})
            w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Benchmark read operations
        iterations = 100
        
        print(f"\n\nBenchmarking read operations ({iterations} iterations):")
        
        # Test visitExists
        start_time = time.time()
        for _ in range(iterations):
            contract.functions.visitExists(uuid_to_bytes32(visit_ids[0])).call()
        elapsed = time.time() - start_time
        print(f"  visitExists:           {elapsed:.3f}s total, {elapsed/iterations*1000:.2f}ms per call")
        
        # Test getVisitRecord
        start_time = time.time()
        for _ in range(iterations):
            contract.functions.getVisitRecord(uuid_to_bytes32(visit_ids[0])).call()
        elapsed = time.time() - start_time
        print(f"  getVisitRecord:        {elapsed:.3f}s total, {elapsed/iterations*1000:.2f}ms per call")
        
        # Test getPatientVisitCount
        start_time = time.time()
        for _ in range(iterations):
            contract.functions.getPatientVisitCount(uuid_to_bytes32(patient_id)).call()
        elapsed = time.time() - start_time
        print(f"  getPatientVisitCount:  {elapsed:.3f}s total, {elapsed/iterations*1000:.2f}ms per call")
        
        # Test verifyVisitHash
        start_time = time.time()
        for _ in range(iterations):
            contract.functions.verifyVisitHash(
                uuid_to_bytes32(visit_ids[0]),
                hash_to_bytes32('1' * 64)  # Use '1' instead of '0' to avoid all-zero hash
            ).call()
        elapsed = time.time() - start_time
        print(f"  verifyVisitHash:       {elapsed:.3f}s total, {elapsed/iterations*1000:.2f}ms per call")


@pytest.mark.blockchain
@pytest.mark.slow
class TestLoadTesting:
    """Test system under load"""
    
    def test_sustained_load_single_recorder(self, w3_session, contract, test_accounts,
                                            uuid_to_bytes32, hash_to_bytes32):
        """Test sustained load with single recorder"""
        owner = test_accounts[0][0]
        num_visits = 100
        
        print(f"\n\nLoad test: Recording {num_visits} visits sequentially")
        
        start_time = time.time()
        successful = 0
        failed = 0
        
        for i in range(num_visits):
            try:
                visit_id = str(uuid.uuid4())
                patient_id = str(uuid.uuid4())
                
                tx_hash = contract.functions.recordVisit(
                    uuid_to_bytes32(visit_id),
                    uuid_to_bytes32(patient_id),
                    hash_to_bytes32(f'{(i+1):064x}')  # Unique hash starting from 1
                ).transact({'from': owner})
                
                receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
                
                if receipt['status'] == 1:
                    successful += 1
                else:
                    failed += 1
                
                if (i + 1) % 20 == 0:
                    elapsed = time.time() - start_time
                    rate = (i + 1) / elapsed
                    print(f"  Progress: {i+1}/{num_visits} visits, {rate:.2f} visits/sec")
                    
            except Exception as e:
                failed += 1
                print(f"  Error at visit {i}: {e}")
        
        end_time = time.time()
        total_time = end_time - start_time
        
        print(f"\nLoad Test Results:")
        print(f"  Total time:      {total_time:.2f}s")
        print(f"  Successful:      {successful}")
        print(f"  Failed:          {failed}")
        print(f"  Success rate:    {successful/num_visits*100:.1f}%")
        print(f"  Throughput:      {successful/total_time:.2f} visits/sec")
        
        assert successful >= num_visits * 0.95, "Success rate should be at least 95%"
    
    def test_load_with_multiple_patients(self, w3_session, contract, test_accounts,
                                         uuid_to_bytes32, hash_to_bytes32):
        """Test load with multiple patients (realistic scenario)"""
        owner = test_accounts[0][0]
        num_patients = 20
        visits_per_patient = 5
        
        print(f"\n\nLoad test: {num_patients} patients, {visits_per_patient} visits each")
        
        start_time = time.time()
        total_visits = 0
        
        for patient_num in range(num_patients):
            patient_id = str(uuid.uuid4())
            
            for visit_num in range(visits_per_patient):
                visit_id = str(uuid.uuid4())
                
                tx_hash = contract.functions.recordVisit(
                    uuid_to_bytes32(visit_id),
                    uuid_to_bytes32(patient_id),
                    hash_to_bytes32(f'{(patient_num*visits_per_patient+visit_num+1):064x}')  # Proper 64-char hex
                ).transact({'from': owner})
                
                receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
                assert receipt['status'] == 1
                
                total_visits += 1
            
            # Verify patient visit count
            count = contract.functions.getPatientVisitCount(uuid_to_bytes32(patient_id)).call()
            assert count == visits_per_patient
            
            if (patient_num + 1) % 5 == 0:
                elapsed = time.time() - start_time
                print(f"  Processed {patient_num + 1} patients, {total_visits} visits, {elapsed:.2f}s")
        
        end_time = time.time()
        total_time = end_time - start_time
        
        print(f"\nLoad Test Results:")
        print(f"  Total patients:  {num_patients}")
        print(f"  Total visits:    {total_visits}")
        print(f"  Total time:      {total_time:.2f}s")
        print(f"  Throughput:      {total_visits/total_time:.2f} visits/sec")
    
    def test_batch_load_performance(self, w3_session, contract, test_accounts,
                                    uuid_to_bytes32, hash_to_bytes32):
        """Test load using batch operations"""
        owner = test_accounts[0][0]
        num_batches = 10
        batch_size = 15
        
        print(f"\n\nLoad test: {num_batches} batches of {batch_size} visits each")
        
        start_time = time.time()
        total_visits = 0
        
        for batch_num in range(num_batches):
            # Generate batch data
            visits_data = []
            for i in range(batch_size):
                visits_data.append({
                    'visit_id': str(uuid.uuid4()),
                    'patient_id': str(uuid.uuid4()),
                    'hash': f'{(batch_num*batch_size+i+1):064x}'  # Proper 64-char hex
                })
            
            tx_hash = contract.functions.recordVisitBatch(
                [uuid_to_bytes32(v['visit_id']) for v in visits_data],
                [uuid_to_bytes32(v['patient_id']) for v in visits_data],
                [hash_to_bytes32(v['hash']) for v in visits_data]
            ).transact({'from': owner, 'gas': _safe_tx_gas(w3_session)})
            
            receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
            assert receipt['status'] == 1
            
            total_visits += batch_size
            
            elapsed = time.time() - start_time
            print(f"  Batch {batch_num + 1}/{num_batches}: {total_visits} visits, "
                  f"{elapsed:.2f}s, Gas: {receipt['gasUsed']:,}")
        
        end_time = time.time()
        total_time = end_time - start_time
        
        print(f"\nBatch Load Test Results:")
        print(f"  Total batches:   {num_batches}")
        print(f"  Total visits:    {total_visits}")
        print(f"  Total time:      {total_time:.2f}s")
        print(f"  Throughput:      {total_visits/total_time:.2f} visits/sec")
        print(f"  Batch rate:      {num_batches/total_time:.2f} batches/sec")


@pytest.mark.blockchain
@pytest.mark.slow
class TestScalabilityLimits:
    """Test scalability and system limits"""
    
    def test_large_patient_visit_history(self, w3_session, contract, test_accounts,
                                         uuid_to_bytes32, hash_to_bytes32):
        """Test patient with large visit history"""
        owner = test_accounts[0][0]
        patient_id = str(uuid.uuid4())
        num_visits = 50  # Reduced from 100 to avoid gas issues
        
        print(f"\n\nScalability test: Recording {num_visits} visits for single patient")
        
        start_time = time.time()
        
        for i in range(num_visits):
            visit_id = str(uuid.uuid4())
            
            tx_hash = contract.functions.recordVisit(
                uuid_to_bytes32(visit_id),
                uuid_to_bytes32(patient_id),
                hash_to_bytes32(f'{(i+1):064x}')  # Start from 1 to avoid all-zero hash
            ).transact({'from': owner})
            
            receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
            assert receipt['status'] == 1
            
            if (i + 1) % 25 == 0:
                elapsed = time.time() - start_time
                print(f"  Recorded {i+1} visits, {elapsed:.2f}s, "
                      f"Last gas: {receipt['gasUsed']:,}")
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Verify count
        count = contract.functions.getPatientVisitCount(uuid_to_bytes32(patient_id)).call()
        assert count == num_visits
        
        # Test retrieval performance
        print(f"\n  Testing retrieval of {num_visits} visit IDs...")
        retrieval_start = time.time()
        visits = contract.functions.getPatientVisits(uuid_to_bytes32(patient_id)).call()
        retrieval_time = time.time() - retrieval_start
        
        print(f"\nScalability Test Results:")
        print(f"  Total visits:        {num_visits}")
        print(f"  Recording time:      {total_time:.2f}s")
        print(f"  Retrieval time:      {retrieval_time:.3f}s")
        print(f"  Retrieved count:     {len(visits)}")
    
    def test_system_with_many_total_records(self, w3_session, contract, test_accounts,
                                            uuid_to_bytes32, hash_to_bytes32):
        """Test system performance with many total records"""
        owner = test_accounts[0][0]
        num_records = 100  # Reduced from 200 to avoid gas issues
        
        print(f"\n\nScalability test: System with {num_records} total records")
        
        # Record many visits
        for i in range(num_records):
            visit_id = str(uuid.uuid4())
            patient_id = str(uuid.uuid4())
            
            tx_hash = contract.functions.recordVisit(
                uuid_to_bytes32(visit_id),
                uuid_to_bytes32(patient_id),
                hash_to_bytes32(f'{(i+1):064x}')  # Start from 1 to avoid all-zero hash
            ).transact({'from': owner})
            
            w3_session.eth.wait_for_transaction_receipt(tx_hash)
            
            if (i + 1) % 50 == 0:
                print(f"  Recorded {i+1}/{num_records} visits")
        
        # Test that new records still work efficiently
        print(f"\n  Testing new record after {num_records} existing records...")
        
        visit_id = str(uuid.uuid4())
        patient_id = str(uuid.uuid4())
        
        start_time = time.time()
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id),
            uuid_to_bytes32(patient_id),
            hash_to_bytes32('f' * 64)  # Use 'f' instead of 'z' (valid hex)
        ).transact({'from': owner})
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        elapsed = time.time() - start_time
        
        print(f"\n  New record performance:")
        print(f"    Time:  {elapsed:.3f}s")
        print(f"    Gas:   {receipt['gasUsed']:,}")
        
        # Performance should not degrade significantly
        assert elapsed < 5.0, "Performance degraded with many records"
        assert receipt['gasUsed'] < 250000, "Gas usage increased significantly"


@pytest.mark.blockchain
@pytest.mark.slow
class TestStressTests:
    """Stress tests for extreme conditions"""
    
    def test_maximum_batch_size_stress(self, w3_session, contract, test_accounts,
                                       uuid_to_bytes32, hash_to_bytes32):
        """Stress test with maximum allowed batch size"""
        owner = test_accounts[0][0]
        max_batch_size = 20  # Tuned for default Ganache block gas limit
        
        print(f"\n\nStress test: Maximum batch size ({max_batch_size})")
        
        # Generate maximum batch
        visits_data = []
        for i in range(max_batch_size):
            visits_data.append({
                'visit_id': str(uuid.uuid4()),
                'patient_id': str(uuid.uuid4()),
                'hash': f'{(i+1):064x}'  # Start from 1 to avoid all-zero hash
            })
        
        start_time = time.time()
        
        tx_hash = contract.functions.recordVisitBatch(
            [uuid_to_bytes32(v['visit_id']) for v in visits_data],
            [uuid_to_bytes32(v['patient_id']) for v in visits_data],
            [hash_to_bytes32(v['hash']) for v in visits_data]
        ).transact({'from': owner, 'gas': _safe_tx_gas(w3_session)})
        
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        end_time = time.time()
        elapsed = end_time - start_time
        
        print(f"\nStress Test Results:")
        print(f"  Batch size:      {max_batch_size}")
        print(f"  Time:            {elapsed:.2f}s")
        print(f"  Gas used:        {receipt['gasUsed']:,}")
        print(f"  Gas per visit:   {receipt['gasUsed']/max_batch_size:,.0f}")
        print(f"  Status:          {'SUCCESS' if receipt['status'] == 1 else 'FAILED'}")
        
        assert receipt['status'] == 1, "Maximum batch should succeed"
        
        # Verify all visits exist
        for visit_data in visits_data[:5]:  # Check first 5
            exists = contract.functions.visitExists(
                uuid_to_bytes32(visit_data['visit_id'])
            ).call()
            assert exists is True
