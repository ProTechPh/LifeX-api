# 11 - Data Model Reference

## accounts.User

- PK: UUID
- fields: username, email, role, status, is_active, is_staff, date_joined, last_activity
- unique: username, email

## patients.Patient

- PK: UUID
- relation: one-to-one `user` (nullable)
- identity: full_name, birthdate
- contact: phone, email, address
- demographics: sex, eye_color, allergies, middle_name, suffix, birthplace, zip_code, civil_status, nationality, weight, height, religion
- emergency: emergency_contact_name, emergency_contact_phone
- encrypted: ssn, didit_id_number
- Didit metadata: verified flag/status/session/verified_at and extracted fields
- indexes: full_name, birthdate

## patients.FaceEnrollment

- one-to-one with patient
- encrypted embedding string
- anti-bruteforce fields: failed counters + lock window

## patients.IDScanLoginSession

- PK: UUID
- session_id unique indexed
- session_token
- optional linked patient
- replay protection: used_for_login, used_at
- expires_at

## clinic.Department

- PK: UUID
- name, description

## clinic.DoctorProfile

- one-to-one with `accounts.User`
- specialization
- optional department
- availability enum

## clinic.QueueCounter

- FK doctor profile
- date
- current_number
- unique together: `(doctor, date)`

## clinic.QueueEntry

- PK: UUID
- FK patient
- FK department (nullable)
- FK doctor profile (nullable)
- queue_number
- status enum
- assigned_by user, nurse user
- created_at, started_at, finished_at
- indexes on status, doctor+status, created_at

## clinic.Vitals

- one-to-one queue entry
- measurements: BP, temp, weight, height, pulse, respiratory rate, SpO2
- triage level enum
- nursing notes
- nurse FK

## clinic.Visit

- PK: UUID
- one-to-one queue entry
- FK patient
- FK doctor profile
- complaint/diagnosis/notes/prescription/lab request
- status enum (`draft`, `final`)
- timestamps
- indexes on patient+created and doctor+created

## integrations.BlockchainRecord

- one-to-one visit
- payload_hash (sha256 hex)
- tx_id nullable
- recorded_at

## audit.AuditLog

- PK: UUID
- user FK nullable
- action enum + resource type/id
- optional patient and visit FK
- ip and user-agent
- created_at
