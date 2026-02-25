# 00A - No-Code System Flow

This page is for people who are not yet coding.  
Goal: understand the full system flow from patient arrival to blockchain proof.

## 1. Who uses the system?

- `Receptionist`: registers patients and places them in queue.
- `Nurse`: records vitals (BP, temperature, pulse, etc.).
- `Doctor`: performs consultation and finalizes visits.
- `Patient`: can log in and view personal information/history.
- `IT Admin`: manages users, audit logs, and blockchain submit tools.

## 2. Main system story (clinic day flow)

### Step 1: Patient arrives

- Receptionist checks if the patient already exists.
- If not, registration starts.

### Step 2: Registration and identity check

- The system uses Didit verification to validate identity.
- Once approved, a patient record and user account are created.
- Optional: face enrollment can be generated from verification image.

### Step 3: Queue stage

- Receptionist adds patient to queue.
- Patient can be assigned directly to doctor or to department first.
- Patient can view current queue status.

### Step 4: Nurse stage

- Nurse records vitals.
- After vitals, queue status becomes `ReadyForDoctor`.

### Step 5: Doctor consultation

- Doctor starts visit.
- Doctor writes complaint, diagnosis, notes, prescription, and lab request.
- Doctor finalizes the visit.

### Step 6: Integrity and blockchain stage

- System creates a hash (fingerprint) of finalized visit.
- Hash is saved locally in the database.
- Optional: hash is submitted to blockchain.
- Verification checks if data still matches original finalized record.

## 3. What is a hash in simple terms?

A hash is like a digital fingerprint of a record.

- If data is the same, hash is the same.
- If even one character changes, hash changes.

This is how tampering is detected.

## 4. What is stored on blockchain vs not stored?

Stored on blockchain:

- visit hash
- visit identifier references

Not stored on blockchain:

- full medical details
- sensitive personal information

Meaning: privacy remains in DB, integrity proof is on-chain.

## 5. How do you know the flow succeeded?

Checklist:

1. Doctor finalized visit.
2. Local blockchain record exists (`payload_hash` exists).
3. If on-chain is enabled, `tx_id` exists.
4. Verify result shows:
- `is_valid = true`
- `hashes_match = true` (when submitted on-chain)

## 6. Common failure cases

- Wrong user role:
- example: using nurse endpoint while logged in as receptionist.

- Wrong flow order:
- trying blockchain submit before visit finalization.

- Missing environment configuration:
- missing RPC URL, private key, or contract address.

## 7. One-line summary

System flow = `register patient -> queue -> vitals -> consultation -> finalize -> hash proof -> optional blockchain anchoring`.
