#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Diagnostic script to identify blockchain contract issues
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
print("BLOCKCHAIN CONTRACT DIAGNOSTICS")
print("=" * 70)
print()

# Step 1: Check connection
print("[1] Checking blockchain connection...")
w3 = Web3(Web3.HTTPProvider(settings.BLOCKCHAIN_RPC_URL))
if w3.is_connected():
    print(f"    [OK] Connected to: {settings.BLOCKCHAIN_RPC_URL}")
    print(f"    Chain ID: {w3.eth.chain_id}")
    print(f"    Latest block: {w3.eth.block_number}")
else:
    print(f"    [FAIL] Cannot connect to {settings.BLOCKCHAIN_RPC_URL}")
    exit(1)
print()

# Step 2: Check account
print("[2] Checking account...")
try:
    account = w3.eth.account.from_key(settings.BLOCKCHAIN_PRIVATE_KEY)
    print(f"    [OK] Account address: {account.address}")
    
    balance = w3.eth.get_balance(account.address)
    balance_eth = w3.from_wei(balance, 'ether')
    print(f"    Balance: {balance_eth} ETH")
    
    if balance == 0:
        print(f"    [WARN] Account has no ETH!")
except Exception as e:
    print(f"    [FAIL] {e}")
    exit(1)
print()

# Step 3: Check contract address
print("[3] Checking contract address...")
contract_address = settings.BLOCKCHAIN_CONTRACT_ADDRESS
print(f"    Contract address: {contract_address}")

# Check if address is valid
if not w3.is_address(contract_address):
    print(f"    [FAIL] Invalid Ethereum address format!")
    exit(1)
else:
    print(f"    [OK] Valid address format")

# Check if contract exists (has bytecode)
code = w3.eth.get_code(contract_address)
if code == b'' or code == b'\x00':
    print(f"    [FAIL] No contract deployed at this address!")
    print(f"    [INFO] The address exists but has no bytecode")
    print(f"    [INFO] This means the contract was never deployed or was destroyed")
    print()
    print("    DIAGNOSIS: Contract not deployed at specified address")
    print("    SOLUTION: Deploy the contract or update BLOCKCHAIN_CONTRACT_ADDRESS")
    exit(1)
else:
    print(f"    [OK] Contract bytecode found ({len(code)} bytes)")
print()

# Step 4: Load and check ABI
print("[4] Checking contract ABI...")
abi_path = BASE_DIR / 'contracts' / 'LifeXMedicalRecords.abi.json'
if not abi_path.exists():
    print(f"    [FAIL] ABI file not found at {abi_path}")
    exit(1)

with open(abi_path, 'r') as f:
    abi = json.load(f)
    
print(f"    [OK] ABI loaded ({len(abi)} functions/events)")
print()

# Step 5: Try to instantiate contract
print("[5] Instantiating contract...")
try:
    contract = w3.eth.contract(address=contract_address, abi=abi)
    print(f"    [OK] Contract object created")
except Exception as e:
    print(f"    [FAIL] {e}")
    exit(1)
print()

# Step 6: Test basic contract calls
print("[6] Testing basic contract calls...")

# Test 1: Call owner() - should always work if contract is correct
print("    Test 1: Calling owner()...")
try:
    owner = contract.functions.owner().call()
    print(f"    [OK] Contract owner: {owner}")
    print(f"    Is our account the owner? {owner.lower() == account.address.lower()}")
except Exception as e:
    print(f"    [FAIL] Cannot call owner(): {e}")
    print(f"    [INFO] This suggests ABI mismatch or wrong contract")
    print()
    print("    DIAGNOSIS: ABI does not match deployed contract")
    print("    SOLUTION: Recompile and redeploy contract, or get correct ABI")
    exit(1)
print()

# Test 2: Call isAuthorized()
print("    Test 2: Calling isAuthorized()...")
try:
    is_auth = contract.functions.isAuthorized(account.address).call()
    print(f"    [OK] Account authorized: {is_auth}")
    
    if not is_auth:
        print(f"    [WARN] Account is not authorized!")
        print(f"    [INFO] Owner is: {owner}")
        print(f"    [INFO] Our account: {account.address}")
        
        if owner.lower() != account.address.lower():
            print(f"    [INFO] We are not the owner, so we need to be authorized")
            print()
            print("    DIAGNOSIS: Account not authorized to record visits")
            print("    SOLUTION: Use owner account or authorize this account")
except Exception as e:
    print(f"    [FAIL] Cannot call isAuthorized(): {e}")
    exit(1)
print()

# Test 3: Call visitExists() with dummy data
print("    Test 3: Calling visitExists() with dummy data...")
try:
    dummy_visit_id = b'\x00' * 32
    exists = contract.functions.visitExists(dummy_visit_id).call()
    print(f"    [OK] visitExists() returned: {exists}")
except Exception as e:
    print(f"    [FAIL] Cannot call visitExists(): {e}")
    exit(1)
print()

# Summary
print("=" * 70)
print("DIAGNOSTIC SUMMARY")
print("=" * 70)
print()
print("Connection: OK")
print("Account: OK")
print("Contract: OK")
print("ABI: OK")
print()
print("All basic checks passed!")
print()
print("If you're still seeing errors, check:")
print("1. Is the account authorized? (if not owner)")
print("2. Are you using the correct contract address?")
print("3. Was the contract recently redeployed?")
print()
print("=" * 70)
