# 14 - Request and Response Examples

Base URL (local):

```txt
http://127.0.0.1:8000
```

Auth header for protected endpoints:

```txt
Authorization: Bearer <access_token>
Content-Type: application/json
```

## 1. Auth

### `POST /auth/login`

Request:

```json
{
  "username_or_email": "doctor",
  "password": "doctor"
}
```

Success `200`:

```json
{
  "access": "eyJhbGciOi...",
  "refresh": "eyJhbGciOi..."
}
```

Error `400`:

```json
{
  "non_field_errors": [
    "Invalid credentials"
  ]
}
```

### `GET /auth/me`

Success `200`:

```json
{
  "id": "4b0baf61-8f61-4a8c-9d9c-8d4a7c86fb2d",
  "username": "doctor",
  "email": "doctor@example.com",
  "role": "doctor",
  "status": "active",
  "is_active": true,
  "date_joined": "2026-02-25T09:40:00Z",
  "full_name": "doctor",
  "patient_id": null,
  "department_id": "f8d0d29b-715a-4d6a-9565-4f923baf4f90",
  "department_name": "General Medicine"
}
```

Error `401`:

```json
{
  "detail": "Authentication credentials were not provided."
}
```

### `POST /auth/face-challenge`

Success `200`:

```json
{
  "challenge_token": "eyJjaGFsbGVuZ2VfdHlwZSI6...",
  "challenge_type": "BLINK",
  "expires_at": "2026-02-25T10:10:20.000000Z"
}
```

### `POST /auth/face-login`

Request:

```json
{
  "challenge_token": "eyJjaGFsbGVuZ2VfdHlwZSI6...",
  "frames": ["<base64_1>", "<base64_2>", "<base64_3>"]
}
```

Success `200`:

```json
{
  "access": "eyJhbGciOi...",
  "refresh": "eyJhbGciOi...",
  "match_score": 0.81,
  "patient_id": "2c4940fc-f1d0-40a4-a1fa-9d5eae5bb44e"
}
```

Error `400`:

```json
{
  "error": "Blink not detected"
}
```

### `POST /auth/id-scan/initiate`

Success `200`:

```json
{
  "session_id": "sess_abc123",
  "session_token": "token_xyz",
  "session_url": "https://verification.didit.me/...",
  "expires_at": "2026-02-25T10:35:00Z"
}
```

### `POST /auth/id-scan/login`

Request:

```json
{
  "session_id": "sess_abc123"
}
```

Success `200`:

```json
{
  "access": "eyJhbGciOi...",
  "refresh": "eyJhbGciOi...",
  "patient_id": "2c4940fc-f1d0-40a4-a1fa-9d5eae5bb44e",
  "verification_data": {
    "first_name": "Juan",
    "last_name": "Dela Cruz",
    "date_of_birth": "1999-05-12",
    "document_type": "National ID"
  }
}
```

Error `400`:

```json
{
  "non_field_errors": [
    "Session has expired"
  ]
}
```

## 2. Registration

### `POST /registration/start-didit`

Success `200`:

```json
{
  "session_id": "sess_abc123",
  "session_number": "DID-00001",
  "url": "https://verification.didit.me/..."
}
```

### `GET /registration/didit-status?session_id=sess_abc123`

Success `200`:

```json
{
  "session_id": "sess_abc123",
  "status": "Approved",
  "extracted": {
    "full_name": "Juan Dela Cruz",
    "first_name": "Juan",
    "middle_name": "Santos",
    "last_name": "Dela Cruz",
    "date_of_birth": "1999-05-12",
    "address": "Manila, PH",
    "document_number": "A1234567",
    "sex": "M"
  }
}
```

### `POST /registration/complete`

Request:

```json
{
  "session_id": "sess_abc123",
  "email": "juan@example.com",
  "phone": "09171234567",
  "address": "Quezon City",
  "first_name": "Juan",
  "middle_name": "Santos",
  "last_name": "Dela Cruz",
  "birthdate": "1999-05-12",
  "sex": "M",
  "religion": "Catholic",
  "emergency_contact_name": "Maria Dela Cruz",
  "emergency_contact_phone": "09170000000"
}
```

Success `200`:

```json
{
  "patient_id": "2c4940fc-f1d0-40a4-a1fa-9d5eae5bb44e",
  "user_id": "4f88e766-c8d7-4ef7-aebe-bccad3c5f9d8",
  "face_enrolled": true,
  "face_enroll_error": null
}
```

Error `400`:

```json
{
  "detail": "Didit status is Declined"
}
```

## 3. Patients

### `GET /patients/search?query=juan`

Success `200`:

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": "2c4940fc-f1d0-40a4-a1fa-9d5eae5bb44e",
      "full_name": "Juan Dela Cruz",
      "birthdate": "1999-05-12",
      "phone": "09171234567",
      "email": "juan@example.com",
      "didit_verified": true,
      "didit_status": "Approved"
    }
  ]
}
```

### `GET /patients/{patient_id}`

Success `200`:

```json
{
  "id": "2c4940fc-f1d0-40a4-a1fa-9d5eae5bb44e",
  "full_name": "Juan Dela Cruz",
  "birthdate": "1999-05-12",
  "phone": "09171234567",
  "email": "juan@example.com",
  "address": "Quezon City",
  "sex": "M",
  "eye_color": null,
  "weight": null,
  "height": null,
  "religion": "Catholic",
  "didit_verified": true,
  "didit_status": "Approved"
}
```

Error `404`:

```json
{
  "detail": "Patient not found"
}
```

## 4. Queue

### `POST /queue/add`

Request:

```json
{
  "patient_id": "2c4940fc-f1d0-40a4-a1fa-9d5eae5bb44e",
  "department_id": "f8d0d29b-715a-4d6a-9565-4f923baf4f90"
}
```

Success `201`:

```json
{
  "id": "bc248943-a6f1-4d75-9c85-0f32526ec76f",
  "patient": "2c4940fc-f1d0-40a4-a1fa-9d5eae5bb44e",
  "patient_name": "Juan Dela Cruz",
  "department": "f8d0d29b-715a-4d6a-9565-4f923baf4f90",
  "department_name": "General Medicine",
  "doctor": null,
  "doctor_name": null,
  "queue_number": 5,
  "status": "WaitingDoctorAssignment",
  "assigned_by": "9f2f4303-6f9f-4329-89db-8df521f39afd",
  "nurse": null,
  "created_at": "2026-02-25T10:20:00Z",
  "started_at": null,
  "finished_at": null,
  "visit_id": null
}
```

Error `400`:

```json
{
  "detail": "department_id is required when doctor_id is not provided"
}
```

### `POST /queue/assign-next`

Request:

```json
{
  "doctor_id": "5de3bd8a-cc8a-4338-b1fb-255f13c25f5e"
}
```

Success `200`: returns updated queue entry (same shape as above) with assigned doctor.

### `GET /queue/me`

Success `200`:

```json
{
  "id": "bc248943-a6f1-4d75-9c85-0f32526ec76f",
  "patient": "2c4940fc-f1d0-40a4-a1fa-9d5eae5bb44e",
  "patient_name": "Juan Dela Cruz",
  "department_name": "General Medicine",
  "queue_number": 5,
  "status": "WaitingNurse",
  "people_ahead": 3
}
```

## 5. Nurse

### `POST /nurse/vitals`

Request:

```json
{
  "queue_entry": "bc248943-a6f1-4d75-9c85-0f32526ec76f",
  "bp_systolic": 120,
  "bp_diastolic": 80,
  "temp_c": 36.8,
  "weight_kg": 65.0,
  "height_cm": 170.0,
  "pulse": 76,
  "resp_rate": 18,
  "spo2": 99.0,
  "triage_level": "low",
  "nursing_notes": "Stable"
}
```

Success `201`:

```json
{
  "queue_entry": "bc248943-a6f1-4d75-9c85-0f32526ec76f",
  "bp_systolic": 120,
  "bp_diastolic": 80,
  "temp_c": 36.8,
  "weight_kg": 65.0,
  "height_cm": 170.0,
  "pulse": 76,
  "resp_rate": 18,
  "spo2": 99.0,
  "triage_level": "low",
  "nursing_notes": "Stable"
}
```

## 6. Doctor / Visits

### `POST /doctor/visits/start`

Request:

```json
{
  "queue_id": "bc248943-a6f1-4d75-9c85-0f32526ec76f"
}
```

Success `200`: returns full visit object with patient + vitals + doctor fields.

### `PATCH /doctor/visits/{visit_id}`

Request:

```json
{
  "complaint": "Headache for 2 days",
  "diagnosis": "Tension headache",
  "doctor_notes": "Hydration and rest advised",
  "prescription_text": "Paracetamol 500mg q6h PRN",
  "lab_request": "None"
}
```

Success `200`: updated visit.

### `POST /doctor/visits/{visit_id}/finalize`

Success `200`: finalized visit with `status: "final"` and `finalized_at`.

Possible error `403`:

```json
{
  "detail": "Forbidden"
}
```

## 7. Admin

### `GET /api-admin/users`

Success `200`: array of users.

### `PATCH /api-admin/users/{user_id}/role`

Request:

```json
{
  "role": "doctor",
  "status": "active",
  "is_active": true,
  "department_id": "f8d0d29b-715a-4d6a-9565-4f923baf4f90"
}
```

Success `200`: updated user payload.

## 8. Blockchain

Pre-check before calling blockchain endpoints:

1. Visit must already be `final`.
2. Env must be configured (`BLOCKCHAIN_ENABLED`, RPC URL, contract, private key).
3. For `submit`, caller must be IT Admin.

### `POST /blockchain/submit`

Request:

```json
{
  "visit_id": "4f9e1690-74e3-4060-bf5c-ec62ca3c7f1a"
}
```

Success `200`:

```json
{
  "detail": "Visit submitted to blockchain",
  "tx_hash": "0xabc123...",
  "visit_id": "4f9e1690-74e3-4060-bf5c-ec62ca3c7f1a"
}
```

Error `400`:

```json
{
  "detail": "Only finalized visits can be submitted to blockchain"
}
```

Error `500` (example when disabled):

```json
{
  "detail": "Blockchain submission failed or disabled"
}
```

Error `500` (example when RPC/contract issue):

```json
{
  "detail": "Blockchain submission failed: Cannot connect to blockchain node"
}
```

### `POST /blockchain/submit-batch`

Request:

```json
{
  "visit_ids": [
    "4f9e1690-74e3-4060-bf5c-ec62ca3c7f1a",
    "13af73ce-d0cf-4dd9-b0d2-4fa2a348e39e"
  ]
}
```

Success `200`:

```json
{
  "detail": "Batch of 2 visits submitted to blockchain",
  "tx_hash": "0xdef456...",
  "count": 2
}
```

Error `400`:

```json
{
  "detail": "Maximum 100 visits per batch"
}
```

### `GET /blockchain/record?visit_id=...`

Success `200`:

```json
{
  "visit_id": "4f9e1690-74e3-4060-bf5c-ec62ca3c7f1a",
  "payload_hash": "f57ea35f41d2f770f6d9a0cb2ec7d4f1b76d80f13857b2d5771d17e657f93295",
  "tx_id": "0xabc123...",
  "recorded_at": "2026-02-25T11:00:00Z",
  "on_blockchain": true
}
```

### `GET /blockchain/verify?visit_id=...`

Success `200`:

```json
{
  "visit_id": "4f9e1690-74e3-4060-bf5c-ec62ca3c7f1a",
  "local_hash_exists": true,
  "blockchain_exists": true,
  "hashes_match": true,
  "is_valid": true,
  "local_hash": "f57ea35f41d2f770f6d9a0cb2ec7d4f1b76d80f13857b2d5771d17e657f93295",
  "blockchain_hash": "f57ea35f41d2f770f6d9a0cb2ec7d4f1b76d80f13857b2d5771d17e657f93295",
  "tx_id": "0xabc123...",
  "error": null
}
```

Failed verify example:

```json
{
  "visit_id": "4f9e1690-74e3-4060-bf5c-ec62ca3c7f1a",
  "local_hash_exists": true,
  "blockchain_exists": true,
  "hashes_match": false,
  "is_valid": false,
  "local_hash": "aaa...",
  "blockchain_hash": "bbb...",
  "tx_id": "0xabc123...",
  "error": "Local and blockchain hashes don't match"
}
```

### Suggested call order after doctor finalizes

1. `GET /blockchain/record?visit_id=...` confirm may local hash.
2. `POST /blockchain/submit` write to chain.
3. `GET /blockchain/record?visit_id=...` check `tx_id`.
4. `GET /blockchain/verify?visit_id=...` check `is_valid=true`.
