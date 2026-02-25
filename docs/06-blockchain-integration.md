# 06 - Blockchain Integration

## Beginner Explanation (Simple)

Sa project na ito, blockchain is used as **proof of integrity**, not storage ng full medical record.

- Full visit data stays in DB (`clinic_visit` table).
- System computes SHA-256 hash of finalized visit data.
- Hash is stored locally in `BlockchainRecord.payload_hash`.
- Optional: same hash is written on-chain (smart contract) and tx hash is stored in `BlockchainRecord.tx_id`.

So may 2 levels of proof:

1. **Local proof**: may hash ka sa database.
2. **On-chain proof**: same hash is anchored sa blockchain tx.

## Scope

Files:

- `integrations/models.py`
- `integrations/blockchain.py`
- `integrations/web3_client.py`
- `integrations/views.py`
- `integrations/management/commands/submit_to_blockchain.py`
- `integrations/management/commands/verify_blockchain.py`
- `contracts/LifeXMedicalRecords.sol`

## Data Model

- `BlockchainRecord`
- one-to-one with `clinic.Visit`
- fields:
- `payload_hash` (sha256 canonical visit snapshot)
- `tx_id` (chain transaction hash, nullable)
- `recorded_at`

Meaning ng fields:

- `payload_hash`: fingerprint ng visit data.
- `tx_id`: proof na na-submit sa chain (null kung local pa lang).
- `recorded_at`: kailan na-create local record.

## Hash Lifecycle

1. doctor finalizes visit
2. `record_visit_hash(visit)` computes canonical JSON hash
3. local `BlockchainRecord` is created/updated
4. if `BLOCKCHAIN_AUTO_SUBMIT=True`, submits on-chain
5. otherwise submit manually through endpoint or command

Important:

- `record_visit_hash()` is called in `doctor_views.VisitFinalizeView`.
- Kahit bumagsak chain submit, local hash record stays.

## Canonical Hash Input

`canonical_visit_payload` includes:

- visit id, patient id, doctor id
- complaint, diagnosis, doctor notes
- prescription and lab request
- visit status
- created/finalized timestamps

JSON is serialized with sorted keys and compact separators before SHA-256.

Why canonical format?

- Para kahit mag-iba order ng JSON keys, same hash pa rin.
- Stable hash = stable integrity checking.

## End-to-End Sequence (Actual Runtime)

1. Doctor finalizes visit (`POST /doctor/visits/{visit_id}/finalize`).
2. Backend sets `Visit.status = final`.
3. Backend creates/updates local `BlockchainRecord` with `payload_hash`.
4. If `BLOCKCHAIN_AUTO_SUBMIT=true`, backend submits to chain agad.
5. If auto submit is off, IT admin runs:
- API: `POST /blockchain/submit`
- or command: `python manage.py submit_to_blockchain`
6. `tx_id` is saved after successful on-chain submission.
7. Verification API compares:
- current visit hash vs local hash
- local hash vs on-chain hash (if tx exists)

## API Endpoints (`/blockchain/`)

- `POST /blockchain/record-visit-hash`
- legacy manual update of `tx_id`
- IT admin only
- `POST /blockchain/submit`
- submit single finalized visit
- IT admin only
- `POST /blockchain/submit-batch`
- batch submit up to 100 visits
- IT admin only
- `GET /blockchain/verify?visit_id=...`
- checks local + blockchain integrity
- doctor, patient, IT admin
- `GET /blockchain/record?visit_id=...`
- returns stored local hash and tx metadata
- doctor, patient, IT admin

Recommended usage:

1. After finalize -> call `/blockchain/record` first.
2. If `tx_id` is null and you want on-chain -> call `/blockchain/submit`.
3. Call `/blockchain/verify` to validate integrity.

## Web3 Client Behavior

- connects to `BLOCKCHAIN_RPC_URL`
- loads ABI from `contracts/LifeXMedicalRecords.abi.json`
- signs with `BLOCKCHAIN_PRIVATE_KEY`
- supports single and batch record functions
- optionally waits for receipt (`BLOCKCHAIN_WAIT_FOR_RECEIPT`)

Under the hood:

- UUIDs are converted to `bytes32`.
- hash hex string is converted to `bytes32`.
- transaction is signed using `BLOCKCHAIN_PRIVATE_KEY`.
- receipt wait can be enabled/disabled.

## Required Blockchain Environment

Minimum:

- `BLOCKCHAIN_ENABLED=true`
- `BLOCKCHAIN_RPC_URL=http://127.0.0.1:7545` (example Ganache)
- `BLOCKCHAIN_CONTRACT_ADDRESS=<deployed_contract_address>`
- `BLOCKCHAIN_PRIVATE_KEY=<authorized_account_private_key>`

Optional:

- `BLOCKCHAIN_AUTO_SUBMIT=true|false`
- `BLOCKCHAIN_WAIT_FOR_RECEIPT=true|false`

If contract ABI is missing, make sure:

- `contracts/LifeXMedicalRecords.abi.json` exists.

## Persistence and Reliability

- Local hash persistence is DB-backed and survives restarts.
- Failed blockchain submission does not remove local hash record.
- Integrity checks can still validate local immutability when tx is missing.

## Common Failure Cases

- `Only finalized visits can be submitted to blockchain`
- fix: finalize visit first.

- `Blockchain submission failed or disabled`
- fix: check `BLOCKCHAIN_ENABLED` and env values.

- `Cannot connect to blockchain node`
- fix: start Ganache/RPC and verify URL/port.

- `Contract ABI not found`
- fix: restore/generate `LifeXMedicalRecords.abi.json`.

- verify result `Local hash doesn't match current visit data`
- meaning: visit data changed after hash creation.

## Quick Manual Verification Checklist

1. Finalize visit.
2. `GET /blockchain/record?visit_id=...`:
- must return `payload_hash`.
3. Submit:
- `POST /blockchain/submit`.
4. Re-check record:
- `tx_id` should be populated.
5. Verify:
- `GET /blockchain/verify?visit_id=...`
- expect: `is_valid=true`, `hashes_match=true`.
