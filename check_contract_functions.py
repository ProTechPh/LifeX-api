#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Check what functions exist in the deployed contract
"""
import os
import sys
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
import json

print("=" * 70)
print("CONTRACT FUNCTION SIGNATURE ANALYSIS")
print("=" * 70)
print()

# Connect
w3 = Web3(Web3.HTTPProvider(settings.BLOCKCHAIN_RPC_URL))
contract_address = settings.BLOCKCHAIN_CONTRACT_ADDRESS

# Get bytecode
code = w3.eth.get_code(contract_address)
print(f"Contract address: {contract_address}")
print(f"Bytecode size: {len(code)} bytes")
print()

# Load our ABI
abi_path = BASE_DIR / 'contracts' / 'LifeXMedicalRecords.abi.json'
with open(abi_path, 'r') as f:
    abi = json.load(f)

print("Functions in our ABI:")
print("-" * 70)
for item in abi:
    if item.get('type') == 'function':
        name = item.get('name')
        inputs = item.get('inputs', [])
        input_types = [inp['type'] for inp in inputs]
        signature = f"{name}({','.join(input_types)})"
        
        # Calculate function selector (first 4 bytes of keccak256 hash)
        selector = w3.keccak(text=signature)[:4].hex()
        
        print(f"  {signature}")
        print(f"    Selector: {selector}")
        print()

print("=" * 70)
print()
print("Now let's try calling each function to see which ones work:")
print("-" * 70)

contract = w3.eth.contract(address=contract_address, abi=abi)
account = w3.eth.account.from_key(settings.BLOCKCHAIN_PRIVATE_KEY)

# Test each view function
test_functions = [
    ('owner', lambda: contract.functions.owner().call()),
    ('isAuthorized', lambda: contract.functions.isAuthorized(account.address).call()),
    ('visitExists', lambda: contract.functions.visitExists(b'\x00' * 32).call()),
    ('getPatientVisitCount', lambda: contract.functions.getPatientVisitCount(b'\x00' * 32).call()),
    ('hashExistsOnChain', lambda: contract.functions.hashExistsOnChain(b'\x00' * 32).call()),
]

for func_name, func_call in test_functions:
    try:
        result = func_call()
        print(f"  [OK] {func_name}() - Works! Result: {result}")
    except Exception as e:
        error_msg = str(e)
        if 'revert' in error_msg.lower():
            print(f"  [FAIL] {func_name}() - REVERTS")
        else:
            print(f"  [FAIL] {func_name}() - Error: {error_msg[:100]}")

print()
print("=" * 70)
print("DIAGNOSIS:")
print("=" * 70)
print()
print("If owner() works but other functions revert, the deployed contract")
print("is likely a different version than the Solidity source code.")
print()
print("SOLUTION: Recompile and redeploy the contract using the current")
print("Solidity source code, then update BLOCKCHAIN_CONTRACT_ADDRESS.")
print()
print("=" * 70)
