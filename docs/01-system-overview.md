# 01 - System Overview

## What This Project Is

LifeX API is a Django REST backend for a clinic workflow with:

- role-based users (`patient`, `receptionist`, `nurse`, `doctor`, `it_admin`)
- patient registration and identity verification (Didit)
- face enrollment and face login
- queue management and consultation workflow
- visit finalization with hash anchoring to blockchain
- audit logging for sensitive actions

## Tech Stack

- Python + Django 4.2
- Django REST Framework + JWT auth (`simplejwt`)
- PostgreSQL (default), SQLite usable for tests/dev
- `django-encrypted-model-fields` for sensitive data at rest
- Didit external API for identity verification
- Web3/EVM smart contract integration
- Pytest + pytest-django + coverage

## High-Level Architecture

1. `accounts` owns authentication, profile, and admin user operations.
2. `patients` owns patient records, registration flow, face and ID-scan logic.
3. `clinic` owns queue, vitals, and visit lifecycle.
4. `integrations` owns Didit and blockchain adapters and endpoints.
5. `audit` captures request-level audit records.
6. `lifex_api` provides global settings, URL composition, middleware.

## Beginner Mental Model

If first time mo sa codebase, isipin mo siya as 3 layers:

1. `API layer` (views + urls): tumatanggap ng request at nagbabalik ng response.
2. `Business layer` (services): dito ang logic (queue number, face match, blockchain submit).
3. `Data layer` (models): dito naka-save sa database ang lahat.

Rule of thumb:

- Kapag may bug sa validation, check `serializers.py`.
- Kapag may bug sa access/roles, check `permissions.py`.
- Kapag maling behavior sa flow, check `views.py` + `services.py`.
- Kapag wrong/missing data, check `models.py` + migrations.

## Request Flow (Typical Visit)

1. Receptionist registers/identifies patient (`registration/*` or `patients/search`).
2. Receptionist adds patient to queue (`queue/add`).
3. Nurse records vitals (`nurse/vitals`), marks ready.
4. Doctor starts visit (`doctor/visits/start`), updates notes, finalizes.
5. Finalize triggers `record_visit_hash` (local DB hash record).
6. Blockchain submit can be automatic or manual (`blockchain/submit`).

## Persistent Data and "No In-Memory Blockchain"

- Visit hashes are persisted in `integrations.BlockchainRecord`.
- Queue state is persisted in `clinic.QueueEntry`.
- Face embeddings are persisted in `patients.FaceEnrollment`.
- ID scan sessions are persisted in `patients.IDScanLoginSession`.
- Blockchain client object is a process singleton, but business state is in DB and chain.

## Main URL Map

- `/auth/`
- `/registration/`
- `/patients/`
- `/face/`
- `/queue/`
- `/nurse/`
- `/doctor/`
- `/api-admin/`
- `/blockchain/`
