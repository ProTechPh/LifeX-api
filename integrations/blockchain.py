import json
import hashlib
import logging
from typing import Optional, List
from django.conf import settings
from django.db.models import Q
from integrations.models import BlockchainRecord

logger = logging.getLogger(__name__)


def canonical_visit_payload(visit):
    """
    Create a canonical (standardized) representation of visit data
    This ensures consistent hashing regardless of field order
    """
    return {
        'id': str(visit.id),
        'patient_id': str(visit.patient_id),
        'doctor_id': str(visit.doctor_id),
        'complaint': visit.complaint,
        'diagnosis': visit.diagnosis,
        'doctor_notes': visit.doctor_notes,
        'prescription_text': visit.prescription_text,
        'lab_request': visit.lab_request,
        'status': visit.status,
        'created_at': visit.created_at.isoformat() if visit.created_at else None,
        'finalized_at': visit.finalized_at.isoformat() if visit.finalized_at else None,
    }


def compute_visit_hash(visit) -> str:
    """
    Compute SHA-256 hash of visit data
    
    Args:
        visit: Visit model instance
    
    Returns:
        Hex string of SHA-256 hash
    """
    payload = canonical_visit_payload(visit)
    raw = json.dumps(payload, sort_keys=True, separators=(',', ':')).encode('utf-8')
    digest = hashlib.sha256(raw).hexdigest()
    return digest


def record_visit_hash(visit, submit_to_blockchain: bool = None):
    """
    Record visit hash locally and optionally submit to blockchain
    
    Args:
        visit: Visit model instance
        submit_to_blockchain: If True, submit to blockchain immediately.
                            If None, use settings.BLOCKCHAIN_AUTO_SUBMIT
    
    Returns:
        BlockchainRecord instance
    """
    # Compute hash
    digest = compute_visit_hash(visit)
    
    # Create or update local record
    record, created = BlockchainRecord.objects.get_or_create(
        visit=visit,
        defaults={'payload_hash': digest},
    )
    
    if not created and record.payload_hash != digest:
        # Hash changed - this shouldn't happen for finalized visits
        if record.tx_id:
            logger.error(
                f"Hash mismatch for on-chain visit {visit.id}. "
                f"Keeping original local hash tied to tx {record.tx_id}."
            )
        else:
            logger.warning(f"Hash mismatch for visit {visit.id}. Updating.")
            record.payload_hash = digest
            record.save(update_fields=['payload_hash'])
    
    # Determine if we should submit to blockchain
    if submit_to_blockchain is None:
        submit_to_blockchain = getattr(settings, 'BLOCKCHAIN_AUTO_SUBMIT', False)
    
    # Submit to blockchain if enabled and not already submitted
    if submit_to_blockchain and not record.tx_id:
        try:
            tx_hash = submit_visit_to_blockchain(visit, record)
            if tx_hash:
                logger.info(f"Visit {visit.id} submitted to blockchain: {tx_hash}")
        except Exception as e:
            logger.error(f"Failed to submit visit {visit.id} to blockchain: {e}")
            # Don't raise - local hash is still recorded
    
    return record


def submit_visit_to_blockchain(visit, record: Optional[BlockchainRecord] = None) -> Optional[str]:
    """
    Submit a visit hash to the blockchain smart contract
    
    Args:
        visit: Visit model instance
        record: BlockchainRecord instance (optional, will be fetched if not provided)
    
    Returns:
        Transaction hash if successful, None otherwise
    """
    # Check if blockchain is enabled
    if not getattr(settings, 'BLOCKCHAIN_ENABLED', False):
        logger.info("Blockchain submission disabled in settings")
        return None
    
    try:
        # Import here to avoid circular imports and allow graceful degradation
        from integrations.web3_client import get_blockchain_client
        
        # Get or fetch record
        if record is None:
            record = BlockchainRecord.objects.filter(visit=visit).first()
            if not record:
                # Ensure a local hash exists even when submit is called directly
                digest = compute_visit_hash(visit)
                record, _ = BlockchainRecord.objects.get_or_create(
                    visit=visit,
                    defaults={'payload_hash': digest}
                )
        
        # Check if already submitted
        if record.tx_id:
            logger.info(f"Visit {visit.id} already submitted to blockchain: {record.tx_id}")
            return record.tx_id
        
        # Get blockchain client
        client = get_blockchain_client()
        
        # Submit to blockchain
        tx_hash = client.record_visit(
            visit_id=str(visit.id),
            patient_id=str(visit.patient_id),
            payload_hash=record.payload_hash
        )
        
        # Update record with transaction hash
        record.tx_id = tx_hash
        record.save(update_fields=['tx_id'])
        
        return tx_hash
        
    except ImportError:
        logger.error("web3 library not installed. Install with: pip install web3")
        return None
    except Exception as e:
        logger.error(f"Failed to submit to blockchain: {e}")
        raise


def submit_visits_batch(visits: List, max_batch_size: int = 50) -> Optional[str]:
    """
    Submit multiple visits to blockchain in a single transaction
    
    Args:
        visits: List of Visit model instances
        max_batch_size: Maximum number of visits per batch
    
    Returns:
        Transaction hash if successful, None otherwise
    """
    if not getattr(settings, 'BLOCKCHAIN_ENABLED', False):
        logger.info("Blockchain submission disabled in settings")
        return None
    
    try:
        from integrations.web3_client import get_blockchain_client

        # Ensure all visits have a local BlockchainRecord before batching
        for visit in visits:
            BlockchainRecord.objects.get_or_create(
                visit=visit,
                defaults={'payload_hash': compute_visit_hash(visit)}
            )
        
        # Filter visits that haven't been submitted yet
        visit_ids = [str(v.id) for v in visits]
        records = BlockchainRecord.objects.filter(
            visit_id__in=visit_ids,
        ).filter(
            Q(tx_id__isnull=True) | Q(tx_id='')
        ).select_related('visit')
        
        if not records:
            logger.info("No visits to submit")
            return None
        
        # Limit batch size
        records = list(records[:max_batch_size])
        
        # Prepare data
        visit_ids = [str(r.visit.id) for r in records]
        patient_ids = [str(r.visit.patient_id) for r in records]
        payload_hashes = [r.payload_hash for r in records]
        
        # Get blockchain client
        client = get_blockchain_client()
        
        # Submit batch
        tx_hash = client.record_visit_batch(
            visit_ids=visit_ids,
            patient_ids=patient_ids,
            payload_hashes=payload_hashes
        )
        
        # Update all records with transaction hash
        BlockchainRecord.objects.filter(
            id__in=[r.id for r in records]
        ).update(tx_id=tx_hash)
        
        logger.info(f"Batch of {len(records)} visits submitted: {tx_hash}")
        return tx_hash
        
    except ImportError:
        logger.error("web3 library not installed")
        return None
    except Exception as e:
        logger.error(f"Failed to submit batch: {e}")
        raise


def verify_visit_integrity(visit) -> dict:
    """
    Verify the integrity of a visit record against blockchain
    
    Args:
        visit: Visit model instance
    
    Returns:
        Dictionary with verification results
    """
    result = {
        'visit_id': str(visit.id),
        'local_hash_exists': False,
        'blockchain_exists': False,
        'hashes_match': False,
        'is_valid': False,
        'local_hash': None,
        'blockchain_hash': None,
        'tx_id': None,
        'error': None
    }
    
    try:
        # Check local record
        record = BlockchainRecord.objects.filter(visit=visit).first()
        if not record:
            result['error'] = "No local blockchain record found"
            return result
        
        result['local_hash_exists'] = True
        result['local_hash'] = record.payload_hash
        result['tx_id'] = record.tx_id
        
        # Compute current hash
        current_hash = compute_visit_hash(visit)
        
        # Check if local hash matches current data
        if current_hash != record.payload_hash:
            result['error'] = "Local hash doesn't match current visit data"
            return result
        
        # Check blockchain if enabled and submitted
        if getattr(settings, 'BLOCKCHAIN_ENABLED', False) and record.tx_id:
            from integrations.web3_client import get_blockchain_client
            
            client = get_blockchain_client()
            
            # Check if visit exists on blockchain
            blockchain_record = client.get_visit_record(str(visit.id))
            
            if blockchain_record:
                result['blockchain_exists'] = True
                result['blockchain_hash'] = blockchain_record['payload_hash']
                
                # Compare hashes
                if record.payload_hash == blockchain_record['payload_hash']:
                    result['hashes_match'] = True
                    result['is_valid'] = True
                else:
                    result['error'] = "Local and blockchain hashes don't match"
            else:
                result['error'] = "Visit not found on blockchain"
        else:
            # If not on blockchain yet, just verify local hash
            result['is_valid'] = True
        
    except Exception as e:
        result['error'] = str(e)
        logger.error(f"Error verifying visit {visit.id}: {e}")
    
    return result
