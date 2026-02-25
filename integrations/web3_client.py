"""
Web3 client for interacting with the LifeXMedicalRecords smart contract
"""
import json
import hashlib
from pathlib import Path
from typing import Optional, List, Dict, Any
from web3 import Web3
from web3.contract import Contract
from web3.exceptions import ContractLogicError
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


class LifeXBlockchainClient:
    """
    Client for interacting with the LifeXMedicalRecords smart contract
    """
    
    def __init__(self):
        """Initialize Web3 connection and load contract"""
        # Connect to blockchain node
        self.w3 = Web3(Web3.HTTPProvider(settings.BLOCKCHAIN_RPC_URL))
        
        if not self.w3.is_connected():
            logger.error("Failed to connect to blockchain node")
            raise ConnectionError("Cannot connect to blockchain node")
        
        # Load contract ABI
        self.contract_abi = self._load_contract_abi()
        
        # Initialize contract
        self.contract_address = settings.BLOCKCHAIN_CONTRACT_ADDRESS
        self.contract: Contract = self.w3.eth.contract(
            address=self.contract_address,
            abi=self.contract_abi
        )
        
        # Load account for signing transactions
        self.account = self.w3.eth.account.from_key(settings.BLOCKCHAIN_PRIVATE_KEY)
        self.account_address = self.account.address
        
        logger.info(f"Blockchain client initialized. Contract: {self.contract_address}")
    
    def _load_contract_abi(self) -> List[Dict]:
        """Load contract ABI from JSON file"""
        abi_path = Path(settings.BASE_DIR) / 'contracts' / 'LifeXMedicalRecords.abi.json'
        
        if not abi_path.exists():
            logger.error(f"Contract ABI not found at {abi_path}")
            raise FileNotFoundError(f"Contract ABI not found at {abi_path}")
        
        with open(abi_path, 'r') as f:
            return json.load(f)
    
    def _uuid_to_bytes32(self, uuid_str: str) -> bytes:
        """Convert UUID string to bytes32 for Solidity"""
        # Remove hyphens and convert to bytes
        uuid_hex = uuid_str.replace('-', '')
        uuid_bytes = bytes.fromhex(uuid_hex)
        # Pad to 32 bytes (UUIDs are 16 bytes, need to pad to bytes32)
        return uuid_bytes.ljust(32, b'\x00')
    
    def _hash_to_bytes32(self, hash_hex: str) -> bytes:
        """Convert hex hash string to bytes32"""
        # Remove '0x' prefix if present
        if hash_hex.startswith('0x'):
            hash_hex = hash_hex[2:]
        return bytes.fromhex(hash_hex)
    
    def _build_transaction(self, function_call) -> Dict:
        """Build transaction with gas estimation"""
        nonce = self.w3.eth.get_transaction_count(self.account_address)
        
        # Estimate gas
        try:
            gas_estimate = function_call.estimate_gas({'from': self.account_address})
            gas_limit = int(gas_estimate * 1.2)  # Add 20% buffer
        except Exception as e:
            logger.warning(f"Gas estimation failed: {e}. Using default.")
            gas_limit = 500000
        
        # Build transaction
        transaction = function_call.build_transaction({
            'from': self.account_address,
            'nonce': nonce,
            'gas': gas_limit,
            'gasPrice': self.w3.eth.gas_price,
        })
        
        return transaction
    
    def _sign_and_send_transaction(self, transaction: Dict) -> str:
        """Sign and send transaction, return transaction hash"""
        # Sign transaction
        signed_txn = self.w3.eth.account.sign_transaction(
            transaction,
            private_key=settings.BLOCKCHAIN_PRIVATE_KEY
        )
        
        # Send transaction (web3.py v7+ uses raw_transaction instead of rawTransaction)
        tx_hash = self.w3.eth.send_raw_transaction(signed_txn.raw_transaction)
        
        # Wait for receipt (optional, can be made async)
        if settings.BLOCKCHAIN_WAIT_FOR_RECEIPT:
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
            if receipt['status'] != 1:
                raise Exception(f"Transaction failed: {tx_hash.hex()}")
        
        return tx_hash.hex()
    
    def record_visit(
        self,
        visit_id: str,
        patient_id: str,
        payload_hash: str
    ) -> str:
        """
        Record a single visit hash on the blockchain
        
        Args:
            visit_id: UUID of the visit
            patient_id: UUID of the patient
            payload_hash: SHA-256 hash of the visit data (hex string)
        
        Returns:
            Transaction hash
        """
        try:
            # Convert to bytes32
            visit_id_bytes = self._uuid_to_bytes32(visit_id)
            patient_id_bytes = self._uuid_to_bytes32(patient_id)
            payload_hash_bytes = self._hash_to_bytes32(payload_hash)
            
            # Build function call
            function_call = self.contract.functions.recordVisit(
                visit_id_bytes,
                patient_id_bytes,
                payload_hash_bytes
            )
            
            # Build, sign, and send transaction
            transaction = self._build_transaction(function_call)
            tx_hash = self._sign_and_send_transaction(transaction)
            
            logger.info(f"Visit recorded on blockchain. TX: {tx_hash}")
            return tx_hash
            
        except ContractLogicError as e:
            logger.error(f"Contract logic error: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to record visit: {e}")
            raise
    
    def record_visit_batch(
        self,
        visit_ids: List[str],
        patient_ids: List[str],
        payload_hashes: List[str]
    ) -> str:
        """
        Record multiple visits in a single transaction
        
        Args:
            visit_ids: List of visit UUIDs
            patient_ids: List of patient UUIDs
            payload_hashes: List of SHA-256 hashes
        
        Returns:
            Transaction hash
        """
        try:
            if len(visit_ids) != len(patient_ids) or len(visit_ids) != len(payload_hashes):
                raise ValueError("All arrays must have the same length")
            
            if len(visit_ids) > 100:
                raise ValueError("Batch size cannot exceed 100")
            
            # Convert all to bytes32
            visit_ids_bytes = [self._uuid_to_bytes32(vid) for vid in visit_ids]
            patient_ids_bytes = [self._uuid_to_bytes32(pid) for pid in patient_ids]
            payload_hashes_bytes = [self._hash_to_bytes32(h) for h in payload_hashes]
            
            # Build function call
            function_call = self.contract.functions.recordVisitBatch(
                visit_ids_bytes,
                patient_ids_bytes,
                payload_hashes_bytes
            )
            
            # Build, sign, and send transaction
            transaction = self._build_transaction(function_call)
            tx_hash = self._sign_and_send_transaction(transaction)
            
            logger.info(f"Batch of {len(visit_ids)} visits recorded. TX: {tx_hash}")
            return tx_hash
            
        except Exception as e:
            logger.error(f"Failed to record batch: {e}")
            raise
    
    def get_visit_record(self, visit_id: str) -> Optional[Dict[str, Any]]:
        """
        Get visit record from blockchain
        
        Args:
            visit_id: UUID of the visit
        
        Returns:
            Dictionary with visit record data or None if not found
        """
        try:
            visit_id_bytes = self._uuid_to_bytes32(visit_id)
            
            result = self.contract.functions.getVisitRecord(visit_id_bytes).call()
            
            # Unpack result
            visit_id_ret, patient_id_ret, payload_hash, timestamp, recorded_by, exists = result
            
            if not exists:
                return None
            
            return {
                'visit_id': visit_id_ret.hex(),
                'patient_id': patient_id_ret.hex(),
                'payload_hash': payload_hash.hex(),
                'timestamp': timestamp,
                'recorded_by': recorded_by,
                'exists': exists
            }
            
        except Exception as e:
            logger.error(f"Failed to get visit record: {e}")
            return None
    
    def get_patient_visits(self, patient_id: str) -> List[str]:
        """
        Get all visit IDs for a patient
        
        Args:
            patient_id: UUID of the patient
        
        Returns:
            List of visit ID hex strings
        """
        try:
            patient_id_bytes = self._uuid_to_bytes32(patient_id)
            
            visit_ids = self.contract.functions.getPatientVisits(patient_id_bytes).call()
            
            return [vid.hex() for vid in visit_ids]
            
        except Exception as e:
            logger.error(f"Failed to get patient visits: {e}")
            return []
    
    def verify_visit_hash(self, visit_id: str, payload_hash: str) -> bool:
        """
        Verify if a visit hash matches the one stored on blockchain
        
        Args:
            visit_id: UUID of the visit
            payload_hash: Expected hash to verify
        
        Returns:
            True if hash matches, False otherwise
        """
        try:
            visit_id_bytes = self._uuid_to_bytes32(visit_id)
            payload_hash_bytes = self._hash_to_bytes32(payload_hash)
            
            is_valid = self.contract.functions.verifyVisitHash(
                visit_id_bytes,
                payload_hash_bytes
            ).call()
            
            return is_valid
            
        except Exception as e:
            logger.error(f"Failed to verify hash: {e}")
            return False
    
    def hash_exists_on_chain(self, payload_hash: str) -> bool:
        """
        Check if a hash exists anywhere on the blockchain
        
        Args:
            payload_hash: Hash to check
        
        Returns:
            True if hash exists
        """
        try:
            payload_hash_bytes = self._hash_to_bytes32(payload_hash)
            
            exists = self.contract.functions.hashExistsOnChain(payload_hash_bytes).call()
            
            return exists
            
        except Exception as e:
            logger.error(f"Failed to check hash existence: {e}")
            return False
    
    def visit_exists(self, visit_id: str) -> bool:
        """
        Check if a visit has been recorded on blockchain
        
        Args:
            visit_id: UUID of the visit
        
        Returns:
            True if visit exists
        """
        try:
            visit_id_bytes = self._uuid_to_bytes32(visit_id)
            
            exists = self.contract.functions.visitExists(visit_id_bytes).call()
            
            return exists
            
        except Exception as e:
            logger.error(f"Failed to check visit existence: {e}")
            return False
    
    def get_patient_visit_count(self, patient_id: str) -> int:
        """
        Get the number of visits for a patient
        
        Args:
            patient_id: UUID of the patient
        
        Returns:
            Number of visits
        """
        try:
            patient_id_bytes = self._uuid_to_bytes32(patient_id)
            
            count = self.contract.functions.getPatientVisitCount(patient_id_bytes).call()
            
            return count
            
        except Exception as e:
            logger.error(f"Failed to get visit count: {e}")
            return 0
    
    def is_authorized(self, address: str) -> bool:
        """
        Check if an address is authorized to record visits
        
        Args:
            address: Ethereum address to check
        
        Returns:
            True if authorized
        """
        try:
            is_auth = self.contract.functions.isAuthorized(address).call()
            return is_auth
        except Exception as e:
            logger.error(f"Failed to check authorization: {e}")
            return False


# Singleton instance
_blockchain_client: Optional[LifeXBlockchainClient] = None


def get_blockchain_client() -> LifeXBlockchainClient:
    """Get or create blockchain client singleton"""
    global _blockchain_client
    
    if _blockchain_client is None:
        _blockchain_client = LifeXBlockchainClient()
    
    return _blockchain_client
