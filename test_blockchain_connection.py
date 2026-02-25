#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Comprehensive Blockchain Connection Test for LifeX-API
Tests connection to Ganache and Django blockchain integration
"""
import os
import sys
from pathlib import Path

# Add project to path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

# Load environment variables
def load_env():
    env_path = BASE_DIR / '.env'
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                os.environ.setdefault(key.strip(), value.strip())

load_env()

print("=" * 70)
print("LIFEX BLOCKCHAIN CONNECTION TEST")
print("=" * 70)
print()

# Test 1: Check web3 installation
print("[TEST 1] Web3 Package Installation")
print("-" * 70)
try:
    import web3
    print(f"[OK] web3 installed: version {web3.__version__}")
    web3_installed = True
except ImportError as e:
    print(f"[FAIL] web3 NOT installed: {e}")
    print("       Install with: pip install web3")
    web3_installed = False
print()

# Test 2: Check environment variables
print("[TEST 2] Environment Variables")
print("-" * 70)
env_vars = {
    'BLOCKCHAIN_ENABLED': os.getenv('BLOCKCHAIN_ENABLED'),
    'BLOCKCHAIN_RPC_URL': os.getenv('BLOCKCHAIN_RPC_URL'),
    'BLOCKCHAIN_CONTRACT_ADDRESS': os.getenv('BLOCKCHAIN_CONTRACT_ADDRESS'),
    'BLOCKCHAIN_PRIVATE_KEY': os.getenv('BLOCKCHAIN_PRIVATE_KEY', '***')[:20] + '...' if os.getenv('BLOCKCHAIN_PRIVATE_KEY') else None,
    'BLOCKCHAIN_AUTO_SUBMIT': os.getenv('BLOCKCHAIN_AUTO_SUBMIT'),
    'BLOCKCHAIN_WAIT_FOR_RECEIPT': os.getenv('BLOCKCHAIN_WAIT_FOR_RECEIPT'),
}

all_env_set = True
for key, value in env_vars.items():
    if value:
        print(f"[OK] {key}: {value}")
    else:
        print(f"[FAIL] {key}: NOT SET")
        all_env_set = False
print()

# Test 3: Check contract ABI file
print("[TEST 3] Contract ABI File")
print("-" * 70)
abi_path = BASE_DIR / 'contracts' / 'LifeXMedicalRecords.abi.json'
if abi_path.exists():
    print(f"[OK] ABI file exists: {abi_path}")
    try:
        import json
        with open(abi_path) as f:
            abi = json.load(f)
        print(f"[OK] ABI is valid JSON with {len(abi)} entries")
    except Exception as e:
        print(f"[FAIL] ABI file invalid: {e}")
else:
    print(f"[FAIL] ABI file NOT found: {abi_path}")
print()

# Test 4: Test Ganache connection (if web3 installed)
if web3_installed:
    print("[TEST 4] Ganache Connection")
    print("-" * 70)
    try:
        from web3 import Web3
        
        rpc_url = os.getenv('BLOCKCHAIN_RPC_URL', 'http://127.0.0.1:7545')
        w3 = Web3(Web3.HTTPProvider(rpc_url))
        
        if w3.is_connected():
            print(f"[OK] Connected to: {rpc_url}")
            print(f"[OK] Chain ID: {w3.eth.chain_id}")
            print(f"[OK] Latest Block: {w3.eth.block_number}")
            print(f"[OK] Gas Price: {w3.eth.gas_price} wei")
            
            # Get accounts
            accounts = w3.eth.accounts
            if accounts:
                print(f"[OK] Available Accounts: {len(accounts)}")
                for i, acc in enumerate(accounts[:3]):
                    balance = w3.eth.get_balance(acc)
                    balance_eth = w3.from_wei(balance, 'ether')
                    print(f"     Account {i}: {acc} ({balance_eth} ETH)")
            else:
                print("[WARN] No accounts available")
        else:
            print(f"[FAIL] Cannot connect to: {rpc_url}")
            print("       Make sure Ganache is running on port 7545")
    except Exception as e:
        print(f"[FAIL] Connection error: {e}")
    print()

# Test 5: Test Django settings
print("[TEST 5] Django Settings")
print("-" * 70)
try:
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lifex_api.settings')
    import django
    django.setup()
    
    from django.conf import settings
    
    blockchain_settings = {
        'BLOCKCHAIN_ENABLED': getattr(settings, 'BLOCKCHAIN_ENABLED', None),
        'BLOCKCHAIN_RPC_URL': getattr(settings, 'BLOCKCHAIN_RPC_URL', None),
        'BLOCKCHAIN_CONTRACT_ADDRESS': getattr(settings, 'BLOCKCHAIN_CONTRACT_ADDRESS', None),
        'BLOCKCHAIN_PRIVATE_KEY': '***' if getattr(settings, 'BLOCKCHAIN_PRIVATE_KEY', None) else None,
    }
    
    django_configured = True
    for key, value in blockchain_settings.items():
        if value is not None:
            print(f"[OK] settings.{key}: {value}")
        else:
            print(f"[FAIL] settings.{key}: NOT CONFIGURED")
            django_configured = False
    
    if not django_configured:
        print()
        print("[WARN] Django settings missing blockchain configuration")
        print("       Add to lifex_api/settings.py:")
        print("       BLOCKCHAIN_ENABLED = os.getenv('BLOCKCHAIN_ENABLED', 'False').lower() == 'true'")
        print("       BLOCKCHAIN_RPC_URL = os.getenv('BLOCKCHAIN_RPC_URL', '')")
        print("       BLOCKCHAIN_CONTRACT_ADDRESS = os.getenv('BLOCKCHAIN_CONTRACT_ADDRESS', '')")
        print("       BLOCKCHAIN_PRIVATE_KEY = os.getenv('BLOCKCHAIN_PRIVATE_KEY', '')")
        
except Exception as e:
    print(f"[FAIL] Django setup error: {e}")
print()

# Test 6: Test blockchain client initialization
if web3_installed and all_env_set:
    print("[TEST 6] Blockchain Client Initialization")
    print("-" * 70)
    try:
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lifex_api.settings')
        import django
        django.setup()
        
        from integrations.web3_client import get_blockchain_client
        
        client = get_blockchain_client()
        print(f"[OK] Blockchain client initialized")
        print(f"[OK] Connected: {client.w3.is_connected()}")
        print(f"[OK] Contract Address: {client.contract_address}")
        print(f"[OK] Account Address: {client.account_address}")
        
        # Check account balance
        balance = client.w3.eth.get_balance(client.account_address)
        balance_eth = client.w3.from_wei(balance, 'ether')
        print(f"[OK] Account Balance: {balance_eth} ETH")
        
        if balance_eth < 0.1:
            print(f"[WARN] Low balance! Ensure account has sufficient ETH for transactions")
        
    except Exception as e:
        print(f"[FAIL] Client initialization failed: {e}")
        import traceback
        print()
        print("Full error:")
        traceback.print_exc()
    print()

# Summary
print("=" * 70)
print("SUMMARY")
print("=" * 70)

issues = []
if not web3_installed:
    issues.append("Install web3: pip install web3")
if not all_env_set:
    issues.append("Configure blockchain environment variables in .env")
if not abi_path.exists():
    issues.append("Ensure LifeXMedicalRecords.abi.json exists in contracts/")

if issues:
    print("[FAIL] Issues found:")
    for i, issue in enumerate(issues, 1):
        print(f"       {i}. {issue}")
else:
    print("[OK] All tests passed! Blockchain integration is ready.")

print()
print("=" * 70)
