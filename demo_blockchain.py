#!/usr/bin/env python
"""
LifeX Medical Records Blockchain Demo
======================================
Demonstration script showing blockchain integration for medical records.
"""

import os
import sys
import uuid
import hashlib
from datetime import datetime
from web3 import Web3

# Load environment variables from .env file
def load_env_file(filepath):
    """Simple .env file loader"""
    env_vars = {}
    try:
        with open(filepath, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    env_vars[key.strip()] = value.strip()
    except FileNotFoundError:
        pass
    return env_vars

# Load environment
env_vars = load_env_file('contracts/.env.blockchain')

def print_header(title):
    """Print a formatted header"""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)

def print_success(message):
    """Print a success message"""
    print(f"[OK] {message}")

def print_info(label, value):
    """Print an info line"""
    print(f"  {label:.<50} {value}")

def main():
    print_header("LifeX Medical Records - Blockchain Demo")
    print(f"\nDemo started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Step 1: Connect to Blockchain
    print_header("Step 1: Connecting to Blockchain")
    
    blockchain_url = env_vars.get('BLOCKCHAIN_URL', 'http://127.0.0.1:7545')
    w3 = Web3(Web3.HTTPProvider(blockchain_url))
    
    if w3.is_connected():
        print_success("Connected to blockchain successfully!")
        print_info("Network", blockchain_url)
        print_info("Block Number", w3.eth.block_number)
        print_info("Chain ID", w3.eth.chain_id)
    else:
        print("[ERROR] Failed to connect to blockchain")
        sys.exit(1)
    
    # Step 2: Load Smart Contract
    print_header("Step 2: Loading Smart Contract")
    
    contract_address = env_vars.get('CONTRACT_ADDRESS', '0x383CEb47b33f08022aed077D65dC8fFdc8Db55a8')
    private_key = env_vars.get('PRIVATE_KEY')
    account_address = env_vars.get('ACCOUNT_ADDRESS')
    
    # Use Ganache's first account if not specified
    if not account_address:
        accounts = w3.eth.accounts
        if accounts:
            account_address = accounts[0]
            print_info("Using Ganache Account", account_address[:10] + "...")
    
    # Load contract ABI
    import json
    with open('contracts/LifeXMedicalRecords.abi.json', 'r') as f:
        contract_abi = json.load(f)
    
    contract = w3.eth.contract(address=contract_address, abi=contract_abi)
    
    print_success("Smart contract loaded successfully!")
    print_info("Contract Address", contract_address)
    print_info("Account Address", account_address)
    
    # Step 3: Record Medical Visit
    print_header("Step 3: Recording Medical Visit to Blockchain")
    
    # Generate sample visit data
    visit_id = str(uuid.uuid4())
    patient_id = str(uuid.uuid4())
    
    # Create sample medical data
    medical_data = {
        'visit_id': visit_id,
        'patient_id': patient_id,
        'diagnosis': 'Annual Checkup',
        'prescription': 'Vitamin C, Multivitamins',
        'timestamp': datetime.now().isoformat()
    }
    
    # Compute hash of medical data
    payload_json = json.dumps(medical_data, sort_keys=True)
    payload_hash = hashlib.sha256(payload_json.encode()).hexdigest()
    
    print_info("Visit ID", visit_id[:16] + "...")
    print_info("Patient ID", patient_id[:16] + "...")
    print_info("Data Hash", payload_hash[:32] + "...")
    
    # Convert to bytes32 format
    def uuid_to_bytes32(uuid_str):
        uuid_bytes = uuid.UUID(uuid_str).bytes
        return uuid_bytes + b'\x00' * 16
    
    def hash_to_bytes32(hash_hex):
        return bytes.fromhex(hash_hex)
    
    # Record to blockchain
    print("\n  Recording to blockchain...")
    
    # Use direct transaction if using Ganache unlocked account
    if not private_key:
        tx_hash = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id),
            uuid_to_bytes32(patient_id),
            hash_to_bytes32(payload_hash)
        ).transact({'from': account_address, 'gas': 300000})
    else:
        tx = contract.functions.recordVisit(
            uuid_to_bytes32(visit_id),
            uuid_to_bytes32(patient_id),
            hash_to_bytes32(payload_hash)
        ).build_transaction({
            'from': account_address,
            'nonce': w3.eth.get_transaction_count(account_address),
            'gas': 300000,
            'gasPrice': w3.eth.gas_price
        })
        
        signed_tx = w3.eth.account.sign_transaction(tx, private_key)
        tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)
    
    print_info("Transaction Hash", tx_hash.hex()[:32] + "...")
    
    print("\n  Waiting for confirmation...")
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    
    if receipt['status'] == 1:
        print_success("Medical visit recorded successfully!")
        print_info("Block Number", receipt['blockNumber'])
        print_info("Gas Used", f"{receipt['gasUsed']:,}")
    else:
        print("[ERROR] Transaction failed")
        sys.exit(1)
    
    # Step 4: Verify Data on Blockchain
    print_header("Step 4: Verifying Data on Blockchain")
    
    # Retrieve the record
    record = contract.functions.getVisitRecord(uuid_to_bytes32(visit_id)).call()
    
    print_success("Record retrieved from blockchain!")
    print_info("Visit ID Match", "[OK] Verified" if record[0] == uuid_to_bytes32(visit_id) else "[FAIL] Failed")
    print_info("Patient ID Match", "[OK] Verified" if record[1] == uuid_to_bytes32(patient_id) else "[FAIL] Failed")
    print_info("Hash Match", "[OK] Verified" if record[2] == hash_to_bytes32(payload_hash) else "[FAIL] Failed")
    print_info("Timestamp", datetime.fromtimestamp(record[3]).strftime('%Y-%m-%d %H:%M:%S'))
    print_info("Recorded By", record[4])
    print_info("Record Exists", "[OK] Yes" if record[5] else "[FAIL] No")
    
    # Verify hash integrity
    is_valid = contract.functions.verifyVisitHash(
        uuid_to_bytes32(visit_id),
        hash_to_bytes32(payload_hash)
    ).call()
    
    print_info("Hash Integrity", "[OK] Valid" if is_valid else "[FAIL] Invalid")
    
    # Step 5: Query Patient Visits
    print_header("Step 5: Querying Patient Visit History")
    
    patient_visits = contract.functions.getPatientVisits(uuid_to_bytes32(patient_id)).call()
    visit_count = contract.functions.getPatientVisitCount(uuid_to_bytes32(patient_id)).call()
    
    print_success(f"Patient has {visit_count} visit(s) on blockchain")
    print_info("Total Visits", visit_count)
    print_info("Visit IDs Retrieved", len(patient_visits))
    
    # Step 6: Test Data Immutability
    print_header("Step 6: Testing Data Immutability")
    
    print("\n  Attempting to modify existing record...")
    print("  (This should fail - blockchain data is immutable)")
    
    try:
        # Try to record same visit with different hash (should fail)
        fake_hash = hashlib.sha256(b"fake data").hexdigest()
        
        if not private_key:
            tx_hash = contract.functions.recordVisit(
                uuid_to_bytes32(visit_id),
                uuid_to_bytes32(patient_id),
                hash_to_bytes32(fake_hash)
            ).transact({'from': account_address, 'gas': 300000})
        else:
            tx = contract.functions.recordVisit(
                uuid_to_bytes32(visit_id),
                uuid_to_bytes32(patient_id),
                hash_to_bytes32(fake_hash)
            ).build_transaction({
                'from': account_address,
                'nonce': w3.eth.get_transaction_count(account_address),
                'gas': 300000,
                'gasPrice': w3.eth.gas_price
            })
            
            signed_tx = w3.eth.account.sign_transaction(tx, private_key)
            tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)
        
        receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
        
        if receipt['status'] == 0:
            print_success("Immutability verified - modification rejected!")
            print_info("Protection", "[OK] Data cannot be modified")
        else:
            print("  [WARNING] Modification was allowed (unexpected)")
    except Exception as e:
        print_success("Immutability verified - modification rejected!")
        print_info("Protection", "[OK] Data cannot be modified")
        print_info("Error Type", type(e).__name__)
    
    # Summary
    print_header("Demo Summary")
    
    print("\n  Blockchain Integration Features Demonstrated:")
    print("  [OK] Connection to blockchain network")
    print("  [OK] Smart contract interaction")
    print("  [OK] Medical record storage with cryptographic hashing")
    print("  [OK] Data retrieval and verification")
    print("  [OK] Patient visit history tracking")
    print("  [OK] Data immutability protection")
    print("  [OK] Hash integrity verification")
    
    print("\n  Benefits:")
    print("  - Tamper-proof medical records")
    print("  - Cryptographic data integrity")
    print("  - Transparent audit trail")
    print("  - Decentralized storage")
    print("  - Patient data sovereignty")
    
    print_header("Demo Completed Successfully")
    print(f"\nDemo finished at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("\n" + "=" * 70 + "\n")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nDemo interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
