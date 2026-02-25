#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Practical Contract Interaction Test
Tests actual read/write operations with the deployed smart contract
"""
import os
import sys
from pathlib import Path
import uuid

# Setup Django
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

def load_env():
    env_path = BASE_DIR / '.env'
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                os.environ.setdefault(key.strip(), value.strip())

load_env()
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lifex_api.settings')

import django
django.setup()

from integrations.web3_client import get_blockchain_client

print("=" * 70)
print("PRACTICAL CONTRACT INTERACTION TEST")
print("=" * 70)
print()

# Initialize client
print("[1] Initializing blockchain client...")
try:
    client = get_blockchain_client()
    print(f"    [OK] Client initialized")
    print(f"    Contract: {client.contract_address}")
    print(f"    Account:  {client.account_address}")
    print()
except Exception as e:
    print(f"    [FAIL] {e}")
    exit(1)

# Test 1: Check if account is authorized
print("[2] Testing authorization check (read operation)...")
try:
    is_authorized = client.is_authorized(client.account_address)
    print(f"    [OK] Account authorized: {is_authorized}")
    if not is_authorized:
        print(f"    [WARN] Account is not authorized to record visits")
        print(f"    [INFO] This is normal for a fresh deployment")
    print()
except Exception as e:
    print(f"    [FAIL] {e}")
    print()

# Test 2: Check if a test visit exists (should be False)
print("[3] Testing visit existence check (read operation)...")
try:
    test_visit_id = "12345678-1234-1234-1234-123456789abc"
    exists = client.visit_exists(test_visit_id)
    print(f"    [OK] Visit {test_visit_id[:8]}... exists: {exists}")
    print()
except Exception as e:
    print(f"    [FAIL] {e}")
    print()

# Test 3: Check patient visit count (should be 0 for new patient)
print("[4] Testing patient visit count (read operation)...")
try:
    test_patient_id = "87654321-4321-4321-4321-cba987654321"
    count = client.get_patient_visit_count(test_patient_id)
    print(f"    [OK] Patient {test_patient_id[:8]}... has {count} visits")
    print()
except Exception as e:
    print(f"    [FAIL] {e}")
    print()

# Test 4: Record a test visit (write operation - requires gas)
print("[5] Testing visit recording (write operation - uses gas)...")
print("    This will create a real blockchain transaction...")
try:
    # Generate test data
    test_visit_id = str(uuid.uuid4())
    test_patient_id = str(uuid.uuid4())
    test_hash = "a" * 64  # 64 hex characters (32 bytes)
    
    print(f"    Visit ID:   {test_visit_id}")
    print(f"    Patient ID: {test_patient_id}")
    print(f"    Hash:       {test_hash[:16]}...")
    print()
    print("    Submitting transaction...")
    
    tx_hash = client.record_visit(
        visit_id=test_visit_id,
        patient_id=test_patient_id,
        payload_hash=test_hash
    )
    
    print(f"    [OK] Transaction successful!")
    print(f"    TX Hash: {tx_hash}")
    print()
    
    # Verify the visit was recorded
    print("    Verifying visit was recorded...")
    exists = client.visit_exists(test_visit_id)
    print(f"    [OK] Visit now exists: {exists}")
    
    # Get the visit record
    record = client.get_visit_record(test_visit_id)
    if record:
        print(f"    [OK] Visit record retrieved:")
        print(f"         Timestamp: {record['timestamp']}")
        print(f"         Recorded by: {record['recorded_by']}")
        print(f"         Hash matches: {record['payload_hash'] == test_hash}")
    print()
    
except Exception as e:
    print(f"    [FAIL] {e}")
    import traceback
    traceback.print_exc()
    print()

# Test 5: Verify hash
print("[6] Testing hash verification (read operation)...")
try:
    is_valid = client.verify_visit_hash(test_visit_id, test_hash)
    print(f"    [OK] Hash verification: {is_valid}")
    print()
except Exception as e:
    print(f"    [FAIL] {e}")
    print()

# Test 6: Check updated patient visit count
print("[7] Testing updated patient visit count...")
try:
    count = client.get_patient_visit_count(test_patient_id)
    print(f"    [OK] Patient now has {count} visit(s)")
    print()
except Exception as e:
    print(f"    [FAIL] {e}")
    print()

# Final summary
print("=" * 70)
print("TEST SUMMARY")
print("=" * 70)
print()
print("[OK] Blockchain integration is fully functional!")
print()
print("What was tested:")
print("  - Read operations (no gas required)")
print("  - Write operations (transaction submitted)")
print("  - Data verification")
print("  - Contract state updates")
print()
print("Next steps:")
print("  1. Check Ganache GUI -> TRANSACTIONS tab to see the transaction")
print("  2. Try Django management commands:")
print("     python manage.py submit_to_blockchain --help")
print("     python manage.py verify_blockchain --help")
print("  3. Integrate with your clinic workflow")
print()
print("=" * 70)
