"""
Blockchain-specific pytest fixtures for smart contract testing
"""
import pytest
import json
import time
from pathlib import Path
from web3 import Web3
from web3.exceptions import Web3RPCError
from eth_account import Account
import uuid
from typing import Dict, List, Tuple
from django.conf import settings


@pytest.fixture(scope='session')
def w3_session():
    """
    Session-scoped Web3 connection to test blockchain
    Uses Ganache or other test network
    """
    w3 = Web3(Web3.HTTPProvider(settings.BLOCKCHAIN_RPC_URL))
    
    if not w3.is_connected():
        pytest.skip("Blockchain node not available for testing")
    
    return w3


@pytest.fixture(scope='session')
def contract_abi():
    """Load contract ABI from JSON file"""
    abi_path = Path(settings.BASE_DIR) / 'contracts' / 'LifeXMedicalRecords.abi.json'
    
    if not abi_path.exists():
        pytest.skip("Contract ABI not found")
    
    with open(abi_path, 'r') as f:
        return json.load(f)


@pytest.fixture(scope='session')
def compiled_contract(contract_abi):
    """
    Compile contract from source for testing
    Returns (abi, bytecode) tuple
    """
    try:
        from solcx import compile_source, install_solc, get_installed_solc_versions
        
        # Ensure compiler is installed
        if '0.8.19' not in [str(v) for v in get_installed_solc_versions()]:
            install_solc('0.8.19')
        
        # Read contract source
        contract_path = Path(settings.BASE_DIR) / 'contracts' / 'LifeXMedicalRecords.sol'
        with open(contract_path, 'r', encoding='utf-8') as f:
            contract_source = f.read()
        
        # Compile
        compiled_sol = compile_source(
            contract_source,
            output_values=['abi', 'bin'],
            solc_version='0.8.19'
        )
        
        contract_id = list(compiled_sol.keys())[0]
        contract_interface = compiled_sol[contract_id]
        
        return contract_interface['abi'], contract_interface['bin']
        
    except ImportError:
        pytest.skip("py-solc-x not installed, using pre-compiled ABI")
        return contract_abi, None


@pytest.fixture
def test_accounts(w3_session):
    """
    Generate test accounts with ETH balance
    Returns list of (address, private_key) tuples
    """
    accounts = []
    
    # Get accounts from Ganache
    ganache_accounts = w3_session.eth.accounts
    
    if len(ganache_accounts) >= 5:
        # Use Ganache accounts (they have ETH pre-funded)
        for i in range(5):
            # For Ganache, we need to get private keys differently
            # For now, return just addresses
            accounts.append((ganache_accounts[i], None))
    else:
        # Generate new accounts (for other test networks)
        for i in range(5):
            account = Account.create()
            accounts.append((account.address, account.key.hex()))
    
    return accounts


@pytest.fixture
def deploy_contract(w3_session, compiled_contract, test_accounts):
    """
    Factory fixture to deploy fresh contract instances
    Returns a function that deploys and returns contract instance
    """
    abi, bytecode = compiled_contract
    
    if bytecode is None:
        pytest.skip("Contract bytecode not available")
    
    def _deploy(deployer_account=None):
        """Deploy contract and return contract instance"""
        if deployer_account is None:
            deployer_account = test_accounts[0][0]
        
        # Create contract instance
        Contract = w3_session.eth.contract(abi=abi, bytecode=bytecode)
        
        tx_hash = None
        # Retry deployment to mitigate intermittent Ganache nonce races.
        for attempt in range(3):
            try:
                if test_accounts[0][1]:
                    # Build deployment transaction with a pending nonce for signed txs
                    nonce = w3_session.eth.get_transaction_count(deployer_account, 'pending')
                    constructor_txn = Contract.constructor().build_transaction({
                        'from': deployer_account,
                        'nonce': nonce,
                        'gas': 3000000,
                        'gasPrice': w3_session.eth.gas_price,
                    })
                    signed_txn = w3_session.eth.account.sign_transaction(
                        constructor_txn,
                        test_accounts[0][1]
                    )
                    tx_hash = w3_session.eth.send_raw_transaction(signed_txn.raw_transaction)
                else:
                    nonce = w3_session.eth.get_transaction_count(deployer_account, 'pending')
                    constructor_txn = Contract.constructor().build_transaction({
                        'from': deployer_account,
                        'nonce': nonce,
                        'gas': 3000000,
                        'gasPrice': w3_session.eth.gas_price,
                    })
                    tx_hash = w3_session.eth.send_transaction(constructor_txn)
                break
            except Web3RPCError as e:
                if attempt == 2:
                    raise
                if 'nonce' not in str(e).lower() and "can't be replaced" not in str(e).lower():
                    raise
                time.sleep(0.2)
        
        # Wait for receipt
        tx_receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
        
        if tx_receipt['status'] != 1:
            raise Exception("Contract deployment failed")
        
        # Return deployed contract instance
        contract_address = tx_receipt['contractAddress']
        contract = w3_session.eth.contract(address=contract_address, abi=abi)
        
        return contract, tx_receipt
    
    return _deploy


@pytest.fixture
def contract(deploy_contract):
    """Deploy a fresh contract for each test"""
    contract_instance, receipt = deploy_contract()
    return contract_instance


@pytest.fixture
def contract_with_receipt(deploy_contract):
    """Deploy a fresh contract and return both contract and receipt"""
    return deploy_contract()


@pytest.fixture
def authorized_accounts(w3_session, contract, test_accounts):
    """
    Setup multiple authorized accounts for testing
    Returns dict with account roles
    """
    owner = test_accounts[0][0]
    recorder1 = test_accounts[1][0]
    recorder2 = test_accounts[2][0]
    unauthorized = test_accounts[3][0]
    
    # Authorize recorder accounts
    if test_accounts[0][1]:
        # With private keys
        for recorder in [recorder1, recorder2]:
            txn = contract.functions.authorizeRecorder(recorder).build_transaction({
                'from': owner,
                'nonce': w3_session.eth.get_transaction_count(owner, 'pending'),
                'gas': 100000,
                'gasPrice': w3_session.eth.gas_price,
            })
            signed = w3_session.eth.account.sign_transaction(txn, test_accounts[0][1])
            tx_hash = w3_session.eth.send_raw_transaction(signed.raw_transaction)
            w3_session.eth.wait_for_transaction_receipt(tx_hash)
    else:
        # With unlocked accounts (Ganache)
        for recorder in [recorder1, recorder2]:
            tx_hash = contract.functions.authorizeRecorder(recorder).transact({'from': owner})
            w3_session.eth.wait_for_transaction_receipt(tx_hash)
    
    return {
        'owner': owner,
        'recorder1': recorder1,
        'recorder2': recorder2,
        'unauthorized': unauthorized,
        'all': test_accounts
    }


@pytest.fixture
def uuid_to_bytes32():
    """Utility function to convert UUID to bytes32"""
    def _convert(uuid_str: str) -> bytes:
        uuid_hex = uuid_str.replace('-', '')
        uuid_bytes = bytes.fromhex(uuid_hex)
        return uuid_bytes.ljust(32, b'\x00')
    return _convert


@pytest.fixture
def hash_to_bytes32():
    """Utility function to convert hex hash to bytes32"""
    def _convert(hash_hex: str) -> bytes:
        if hash_hex.startswith('0x'):
            hash_hex = hash_hex[2:]
        return bytes.fromhex(hash_hex)
    return _convert


@pytest.fixture
def generate_test_visit():
    """Factory to generate test visit data"""
    def _generate():
        return {
            'visit_id': str(uuid.uuid4()),
            'patient_id': str(uuid.uuid4()),
            'payload_hash': 'a' * 64  # 64 hex characters
        }
    return _generate


@pytest.fixture
def gas_tracker():
    """
    Utility to track gas usage across tests
    Returns a tracker object with methods to record and report gas usage
    """
    class GasTracker:
        def __init__(self):
            self.measurements = []
        
        def record(self, operation: str, receipt: Dict):
            """Record gas usage from transaction receipt"""
            self.measurements.append({
                'operation': operation,
                'gas_used': receipt['gasUsed'],
                'tx_hash': receipt['transactionHash'].hex()
            })
        
        def get_stats(self) -> Dict:
            """Get statistics on gas usage"""
            if not self.measurements:
                return {}
            
            gas_values = [m['gas_used'] for m in self.measurements]
            return {
                'total': sum(gas_values),
                'average': sum(gas_values) / len(gas_values),
                'min': min(gas_values),
                'max': max(gas_values),
                'count': len(gas_values),
                'measurements': self.measurements
            }
        
        def report(self):
            """Print gas usage report"""
            stats = self.get_stats()
            if not stats:
                print("No gas measurements recorded")
                return
            
            print("\n" + "=" * 70)
            print("GAS USAGE REPORT")
            print("=" * 70)
            print(f"Total operations: {stats['count']}")
            print(f"Total gas used:   {stats['total']:,}")
            print(f"Average gas:      {stats['average']:,.0f}")
            print(f"Min gas:          {stats['min']:,}")
            print(f"Max gas:          {stats['max']:,}")
            print("\nPer operation:")
            for m in stats['measurements']:
                print(f"  {m['operation']:30s} {m['gas_used']:>10,} gas")
            print("=" * 70)
    
    return GasTracker()


@pytest.fixture
def event_checker(w3_session):
    """
    Utility to check event emissions in transactions
    """
    def _check_events(contract, tx_receipt, event_name: str) -> List[Dict]:
        """
        Extract events from transaction receipt
        Returns list of event arguments
        """
        event = getattr(contract.events, event_name)
        logs = event().process_receipt(tx_receipt)
        return [dict(log['args']) for log in logs]
    
    return _check_events


@pytest.fixture
def send_transaction(w3_session, test_accounts):
    """
    Utility to send transactions with proper signing
    """
    def _send(contract_function, from_account_index=0, **kwargs):
        """
        Send a transaction and return receipt
        
        Args:
            contract_function: Contract function to call
            from_account_index: Index in test_accounts to use
            **kwargs: Additional transaction parameters
        """
        account_address = test_accounts[from_account_index][0]
        private_key = test_accounts[from_account_index][1]
        
        # Build transaction
        txn_params = {
            'from': account_address,
            'nonce': w3_session.eth.get_transaction_count(account_address, 'pending'),
            'gas': kwargs.get('gas', 500000),
            'gasPrice': w3_session.eth.gas_price,
        }
        
        txn = contract_function.build_transaction(txn_params)
        
        # Send transaction
        if private_key:
            signed = w3_session.eth.account.sign_transaction(txn, private_key)
            tx_hash = w3_session.eth.send_raw_transaction(signed.raw_transaction)
        else:
            # Unlocked account (Ganache)
            tx_hash = w3_session.eth.send_transaction(txn)
        
        # Wait for receipt
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
        
        return receipt
    
    return _send
