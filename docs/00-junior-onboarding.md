# 00 - Junior Onboarding (Beginner Guide)

This guide is for developers who are new to Django and this project.

## 1. What does the system do?

Simple flow:

1. A patient arrives at the clinic.
2. The patient is registered (manual details + Didit verification).
3. The patient is placed in queue.
4. A nurse records vitals.
5. A doctor consults and finalizes the visit.
6. The finalized visit is hashed and saved in a blockchain record.

If the reader is non-technical, start here first:

- `docs/00a-no-code-flow.md`

## 2. Important words (Glossary)

- `User`: login account (patient, nurse, doctor, etc.).
- `Patient`: person’s medical profile.
- `QueueEntry`: queue record for a patient.
- `Visit`: doctor consultation record.
- `Vitals`: BP/temp/pulse and other measurements from nurse.
- `BlockchainRecord`: visit hash record plus optional transaction hash.
- `Didit`: third-party identity verification service.

## 3. Project structure to remember

- `accounts/` login, roles, admin APIs
- `patients/` patient profile, registration, face, ID scan
- `clinic/` queue, nurse, doctor visit flow
- `integrations/` Didit and blockchain logic
- `audit/` audit logs
- `lifex_api/` settings and root URLs

## 4. Day 1 setup (safest local setup)

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Use SQLite first (easier for beginners):
- `DB_ENGINE=django.db.backends.sqlite3`
- `DB_NAME=db.sqlite3`

3. Run migrations:
```bash
python manage.py migrate
```

4. Seed users/departments:
```bash
python seed_admin.py
python seed_staff.py
python seed_departments.py
```

5. Start server:
```bash
python manage.py runserver
```

6. Open API docs:
- `http://127.0.0.1:8000/docs/`

## 5. Most important endpoints in order (happy path)

1. Login:
- `POST /auth/login`

2. Register patient (Didit flow):
- `POST /registration/start-didit`
- `GET /registration/didit-status`
- `POST /registration/complete`

3. Add patient to queue:
- `POST /queue/add`

4. Nurse records vitals:
- `POST /nurse/vitals`

5. Doctor starts visit:
- `POST /doctor/visits/start`

6. Doctor updates notes:
- `PATCH /doctor/visits/{visit_id}`

7. Doctor finalizes visit:
- `POST /doctor/visits/{visit_id}/finalize`

8. Verify blockchain/local integrity:
- `GET /blockchain/record?visit_id=...`
- `GET /blockchain/verify?visit_id=...`

Note:

- `record` = local DB proof
- `submit` = on-chain anchoring
- `verify` = compare local/current/on-chain hashes

## 6. How to debug when confused

1. Check user role first (most common issue).
2. Check required serializer fields.
3. Check queue/visit status transitions.
4. Check audit logs:
- `GET /api-admin/audit-logs`
5. Check tests for expected behavior:
- `patients/tests/`
- `clinic/tests/`
- `integrations/tests/`

## 7. What to read next

1. `01-system-overview.md`
2. `04-patients-and-registration.md`
3. `05-clinic-queue-and-visits.md`
4. `06-blockchain-integration.md`
5. `10-api-reference.md`
