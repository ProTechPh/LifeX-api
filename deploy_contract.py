#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Smart Contract Deployment Script
Compiles and deploys LifeXMedicalRecords.sol to Ganache
"""
import os
import sys
import json
from pathlib import Path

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

from web3 import Web3
from django.conf import settings

print("=" * 70)
print("LIFEX MEDICAL RECORDS - CONTRACT DEPLOYMENT")
print("=" * 70)
print()

# Step 1: Check py-solc-x installation
print("[1] Checking Solidity compiler...")
try:
    from solcx import compile_source, install_solc, get_installed_solc_versions
    print("    [OK] py-solc-x is installed")
except ImportError:
    print("    [FAIL] py-solc-x not installed")
    print()
    print("    Please install it:")
    print("    pip install py-solc-x")
    print()
    exit(1)

# Step 2: Install Solidity compiler version
print("[2] Installing Solidity compiler v0.8.19...")
try:
    installed_versions = get_installed_solc_versions()
    if '0.8.19' not in [str(v) for v in installed_versions]:
        print("    Installing solc v0.8.19...")
        install_solc('0.8.19')
        print("    [OK] Installed")
    else:
        print("    [OK] Already installed")
except Exception as e:
    print(f"    [WARN] {e}")
    print("    Continuing anyway...")
print()

# Step 3: Read and compile contract
print("[3] Compiling contract...")
contract_path = BASE_DIR / 'contracts' / 'LifeXMedicalRecords.sol'

if not contract_path.exists():
    print(f"    [FAIL] Contract not found at {contract_path}")
    exit(1)

with open(contract_path, 'r', encoding='utf-8') as f:
    contract_source = f.read()

try:
    from solcx import compile_source
    compiled_sol = compile_source(
        contract_source,
        output_values=['abi', 'bin'],
        solc_version='0.8.19'
    )
    
    # Get contract interface
    contract_id = list(compiled_sol.keys())[0]
    contract_interface = compiled_sol[contract_id]
    
    bytecode = contract_interface['bin']
    abi = contract_interface['abi']
    
    print(f"    [OK] Contract compiled successfully")
    print(f"    Bytecode size: {len(bytecode)} characters")
    print(f"    ABI functions: {len([x for x in abi if x.get('type') == 'function'])}")
    
except Exception as e:
    print(f"    [FAIL] Compilation error: {e}")
    exit(1)
print()

# Step 4: Save ABI to file
print("[4] Saving ABI...")
abi_path = BASE_DIR / 'contracts' / 'LifeXMedicalRecords.abi.json'
try:
    with open(abi_path, 'w', encoding='utf-8') as f:
        json.dump(abi, f, indent=2)
    print(f"    [OK] ABI saved to {abi_path.name}")
except Exception as e:
    print(f"    [FAIL] {e}")
    exit(1)
print()

# Step 5: Connect to blockchain
print("[5] Connecting to blockchain...")
w3 = Web3(Web3.HTTPProvider(settings.BLOCKCHAIN_RPC_URL))

if not w3.is_connected():
    print(f"    [FAIL] Cannot connect to {settings.BLOCKCHAIN_RPC_URL}")
    print("    Make sure Ganache is running!")
    exit(1)

print(f"    [OK] Connected to {settings.BLOCKCHAIN_RPC_URL}")
print(f"    Chain ID: {w3.eth.chain_id}")
print()

# Step 6: Load account
print("[6] Loading deployment account...")
try:
    account = w3.eth.account.from_key(settings.BLOCKCHAIN_PRIVATE_KEY)
    balance = w3.eth.get_balance(account.address)
    balance_eth = w3.from_wei(balance, 'ether')
    
    print(f"    [OK] Account: {account.address}")
    print(f"    Balance: {balance_eth} ETH")
    
    if balance == 0:
        print("    [FAIL] Account has no ETH!")
        exit(1)
        
except Exception as e:
    print(f"    [FAIL] {e}")
    exit(1)
print()

# Step 7: Deploy contract
print("[7] Deploying contract...")
print("    This may take a few seconds...")

try:
    # Create contract instance
    Contract = w3.eth.contract(abi=abi, bytecode=bytecode)
    
    # Build deployment transaction
    nonce = w3.eth.get_transaction_count(account.address)
    
    # Estimate gas
    constructor_txn = Contract.constructor().build_transaction({
        'from': account.address,
        'nonce': nonce,
        'gas': 3000000,  # Set a high gas limit for deployment
        'gasPrice': w3.eth.gas_price,
    })
    
    # Sign transaction
    signed_txn = w3.eth.account.sign_transaction(constructor_txn, settings.BLOCKCHAIN_PRIVATE_KEY)
    
    # Send transaction
    tx_hash = w3.eth.send_raw_transaction(signed_txn.raw_transaction)
    print(f"    Transaction sent: {tx_hash.hex()}")
    
    # Wait for receipt
    print("    Waiting for confirmation...")
    tx_receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
    
    if tx_receipt['status'] != 1:
        print("    [FAIL] Deployment transaction failed!")
        exit(1)
    
    contract_address = tx_receipt['contractAddress']
    print(f"    [OK] Contract deployed!")
    print(f"    Address: {contract_address}")
    print(f"    Block: {tx_receipt['blockNumber']}")
    print(f"    Gas used: {tx_receipt['gasUsed']}")
    
except Exception as e:
    print(f"    [FAIL] Deployment error: {e}")
    import traceback
    traceback.print_exc()
    exit(1)
print()

# Step 8: Verify deployment
print("[8] Verifying deployment...")
try:
    deployed_contract = w3.eth.contract(address=contract_address, abi=abi)
    
    # Test owner() function
    owner = deployed_contract.functions.owner().call()
    print(f"    [OK] Contract owner: {owner}")
    
    # Test isAuthorized() function
    is_auth = deployed_contract.functions.isAuthorized(account.address).call()
    print(f"    [OK] Account authorized: {is_auth}")
    
    # Test visitExists() function
    exists = deployed_contract.functions.visitExists(b'\x00' * 32).call()
    print(f"    [OK] visitExists() works: {exists}")
    
    print("    [OK] All functions working correctly!")
    
except Exception as e:
    print(f"    [FAIL] Verification error: {e}")
    print("    Contract deployed but verification failed!")
    exit(1)
print()

# Step 9: Update .env file
print("[9] Updating .env file...")
env_path = BASE_DIR / '.env'

try:
    if env_path.exists():
        # Read existing .env
        env_lines = env_path.read_text().splitlines()
        
        # Update or add BLOCKCHAIN_CONTRACT_ADDRESS
        updated = False
        for i, line in enumerate(env_lines):
            if line.strip().startswith('BLOCKCHAIN_CONTRACT_ADDRESS='):
                env_lines[i] = f'BLOCKCHAIN_CONTRACT_ADDRESS={contract_address}'
                updated = True
                break
        
        if not updated:
            env_lines.append(f'BLOCKCHAIN_CONTRACT_ADDRESS={contract_address}')
        
        # Write back
        env_path.write_text('\n'.join(env_lines) + '\n')
        print(f"    [OK] Updated BLOCKCHAIN_CONTRACT_ADDRESS in .env")
    else:
        print(f"    [WARN] .env file not found, creating new one...")
        env_path.write_text(f'BLOCKCHAIN_CONTRACT_ADDRESS={contract_address}\n')
        print(f"    [OK] Created .env with contract address")
        
except Exception as e:
    print(f"    [FAIL] {e}")
    print(f"    Please manually update .env with:")
    print(f"    BLOCKCHAIN_CONTRACT_ADDRESS={contract_address}")
print()

# Final summary
print("=" * 70)
print("DEPLOYMENT SUCCESSFUL!")
print("=" * 70)
print()
print(f"Contract Address: {contract_address}")
print(f"Deployed by:      {account.address}")
print(f"Network:          {settings.BLOCKCHAIN_RPC_URL}")
print()
print("Next steps:")
print("  1. Restart your Django server to load the new contract address")
print("  2. Run: python test_contract_interaction.py")
print("  3. All operations should now work correctly!")
print()
print("=" * 70)
