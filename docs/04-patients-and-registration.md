# 04 - Patients and Registration

## Scope

Files:

- `patients/models.py`
- `patients/views.py`
- `patients/serializers.py`
- `patients/registration_views.py`
- `patients/face.py`
- `patients/id_scan.py`
- `patients/liveness.py`
- `patients/permissions.py`

## Core Models

- `Patient`
- demographic + contact data
- Didit verification metadata
- encrypted fields: `ssn`, `didit_id_number`
- `FaceEnrollment`
- one-to-one with patient
- stores encoded embedding and lockout counters
- `IDScanLoginSession`
- replay protection for ID-scan login sessions

## Patient Endpoints (`/patients/`)

- `GET /patients/me` patient self-profile.
- `GET /patients/search` receptionist/nurse/doctor search with pagination.
- query supports `query` or `q`.
- `GET /patients/{patient_id}` detail with patient/clinical access checks.
- `GET /patients/{patient_id}/history` visit history.
- receptionist sees `VisitSummarySerializer`.
- nurse/doctor/patient sees `VisitReadSerializer`.

## Face Enrollment (`/face/`)

- `POST /face/enroll`
- patient can enroll self
- receptionist/nurse/doctor can enroll target patient via `patient_id`
- stores mean embedding from 1-3 images

## Registration Endpoints (`/registration/`)

- `POST /registration/start-didit` starts Didit verification session.
- `GET /registration/didit-callback` callback endpoint returning popup-close HTML.
- `GET /registration/didit-status` polls current Didit status.
- `POST /registration/complete` creates/links user+patient from verified Didit session.

## Registration Creation Logic

`_ensure_patient_from_didit` does:

- normalize extracted data
- detect duplicate by name+DOB
- create or reuse user
- create patient with Didit metadata
- optional face enrollment from liveness reference image
- send set-password email when user email exists

## Face Login Logic Summary

`FaceService.handle_face_login`:

1. verifies challenge token and expiration
2. decodes 3 frames
3. performs passive + active liveness checks
4. computes embeddings and averages them
5. scans stored enrollments and picks best cosine score
6. returns user if score >= `FACE_MATCH_THRESHOLD`

## ID Scan Login Logic Summary

`IDScanService.verify_and_match`:

1. validates stored login session exists, unused, not expired
2. fetches Didit decision and requires status `Approved`
3. patient matching priority:
- exact `didit_session_id`
- ID number + DOB
- fuzzy name + DOB
4. marks session as used and returns patient user

## Access Rules

- IT admin is intentionally blocked from most patient-facing endpoints (`IsNotITAdmin`).
- Clinical access is restricted with role gates and ownership checks for patient users.
