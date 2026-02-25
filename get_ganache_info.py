#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Helper script to get Ganache account information
This helps you configure your .env file for blockchain integration
"""
from web3 import Web3

print("=" * 70)
print("GANACHE ACCOUNT INFORMATION HELPER")
print("=" * 70)
print()

# Connect to Ganache
rpc_url = "http://127.0.0.1:7545"
w3 = Web3(Web3.HTTPProvider(rpc_url))

if not w3.is_connected():
    print("[FAIL] Cannot connect to Ganache at", rpc_url)
    print("       Make sure Ganache is running")
    exit(1)

print(f"[OK] Connected to Ganache: {rpc_url}")
print(f"[OK] Chain ID: {w3.eth.chain_id}")
print(f"[OK] Network ID: {w3.net.version}")
print()

# Get accounts
accounts = w3.eth.accounts
print(f"Available Accounts: {len(accounts)}")
print("-" * 70)

# Show first 3 accounts with balances
for i, account in enumerate(accounts[:3]):
    balance = w3.eth.get_balance(account)
    balance_eth = w3.from_wei(balance, 'ether')
    tx_count = w3.eth.get_transaction_count(account)
    
    print(f"\nAccount {i}:")
    print(f"  Address:      {account}")
    print(f"  Balance:      {balance_eth} ETH")
    print(f"  Transactions: {tx_count}")
    
    # Highlight the account with transactions (likely the one being used)
    if tx_count > 0:
        print(f"  Status:       [ACTIVE - Has {tx_count} transactions]")
        print(f"  Recommended:  Use this account for blockchain operations")

print()
print("=" * 70)
print("IMPORTANT: Getting Private Keys")
print("=" * 70)
print()
print("Ganache GUI Method (Recommended):")
print("  1. Open your Ganache GUI application")
print("  2. Go to the ACCOUNTS tab")
print("  3. Find the account you want to use (Account 0 recommended)")
print("  4. Click the KEY icon on the right side of the account")
print("  5. Copy the PRIVATE KEY shown in the popup")
print("  6. Paste it into your .env file as BLOCKCHAIN_PRIVATE_KEY")
print("     (Remove the '0x' prefix if present)")
print()
print("Account 0 Address: " + accounts[0])
print()
print("=" * 70)
print("CHECKING FOR DEPLOYED CONTRACTS")
print("=" * 70)
print()

# Try to find deployed contracts by checking for contract code at common addresses
print("Scanning for deployed contracts...")
print()

# Check if there are any contracts deployed
# We'll check the transaction history of account 0 to find contract deployments
if w3.eth.get_transaction_count(accounts[0]) > 0:
    print(f"[INFO] Account 0 has {w3.eth.get_transaction_count(accounts[0])} transactions")
    print("[INFO] Checking recent blocks for contract deployments...")
    
    latest_block = w3.eth.block_number
    contracts_found = []
    
    # Check last 50 blocks for contract deployments
    start_block = max(0, latest_block - 50)
    for block_num in range(latest_block, start_block, -1):
        try:
            block = w3.eth.get_block(block_num, full_transactions=True)
            for tx in block.transactions:
                if tx['to'] is None:  # Contract creation
                    receipt = w3.eth.get_transaction_receipt(tx['hash'])
                    if receipt['contractAddress']:
                        # Check if contract has code
                        code = w3.eth.get_code(receipt['contractAddress'])
                        if len(code) > 2:  # More than just '0x'
                            contracts_found.append({
                                'address': receipt['contractAddress'],
                                'block': block_num,
                                'deployer': tx['from'],
                                'tx_hash': tx['hash'].hex()
                            })
        except Exception:
            continue
    
    if contracts_found:
        print(f"\n[OK] Found {len(contracts_found)} deployed contract(s):")
        print()
        for i, contract in enumerate(contracts_found, 1):
            print(f"Contract {i}:")
            print(f"  Address:  {contract['address']}")
            print(f"  Block:    {contract['block']}")
            print(f"  Deployer: {contract['deployer']}")
            print(f"  TX Hash:  {contract['tx_hash']}")
            
            # Check if this might be our LifeXMedicalRecords contract
            code = w3.eth.get_code(contract['address'])
            print(f"  Code Size: {len(code)} bytes")
            
            if contract['deployer'] == accounts[0]:
                print(f"  Status:   [DEPLOYED BY ACCOUNT 0]")
                print(f"  Action:   Add this to .env as BLOCKCHAIN_CONTRACT_ADDRESS")
            print()
    else:
        print("[INFO] No contracts found in recent blocks")
        print("[ACTION] You need to deploy the LifeXMedicalRecords contract")
        print("         See: docs/BLOCKCHAIN_SETUP.md for deployment instructions")
else:
    print("[INFO] Account 0 has no transactions yet")
    print("[ACTION] Deploy the LifeXMedicalRecords contract first")

print()
print("=" * 70)
print("NEXT STEPS")
print("=" * 70)
print()
print("1. Get the private key from Ganache GUI (see instructions above)")
print("2. Update .env file:")
print("   BLOCKCHAIN_PRIVATE_KEY=<your_private_key_without_0x>")
print()
if contracts_found:
    print("3. Update .env file with contract address:")
    print(f"   BLOCKCHAIN_CONTRACT_ADDRESS={contracts_found[0]['address']}")
else:
    print("3. Deploy the smart contract:")
    print("   - See docs/BLOCKCHAIN_SETUP.md")
    print("   - Or use: truffle migrate / hardhat deploy")
    print("   - Then update BLOCKCHAIN_CONTRACT_ADDRESS in .env")
print()
print("4. Run the test again:")
print("   python test_blockchain_connection.py")
print()
print("=" * 70)
