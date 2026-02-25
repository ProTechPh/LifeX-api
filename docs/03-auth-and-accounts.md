# 03 - Auth and Accounts

## Scope

Files:

- `accounts/models.py`
- `accounts/serializers.py`
- `accounts/views.py`
- `accounts/permissions.py`
- `accounts/urls.py`
- `accounts/admin_urls.py`

## User Model

- Custom `accounts.User` with UUID PK.
- Roles: `patient`, `receptionist`, `nurse`, `doctor`, `it_admin`.
- Status: `active`, `suspended`.
- Auth identifier is `username`; login supports username or email.

## Authentication Endpoints (`/auth/`)

- `POST /auth/login` username/email + password -> JWT tokens.
- `POST /auth/refresh` refresh -> new access token.
- `GET /auth/me` current user profile.
- `PATCH /auth/me` update own profile fields exposed by `UserSerializer`.

## Password Setup Flow

- `POST /auth/send-set-password`
- roles allowed: receptionist, it_admin
- can target by `user_id` or `email`
- sends UID+token email
- `POST /auth/set-password`
- validates UID and token
- sets new password

## Face Login Endpoints

- `POST /auth/face-challenge` issues challenge token + action (`BLINK`, `TURN_LEFT`, `TURN_RIGHT`).
- `POST /auth/face-login` validates challenge, runs liveness, does embedding match, returns JWT on success.

## ID Scan Login Endpoints

- `POST /auth/id-scan/initiate` creates Didit login session and stores `IDScanLoginSession`.
- `POST /auth/id-scan/login` verifies session + Didit decision and maps to patient user.

## Admin Endpoints (`/api-admin/`)

- `GET /api-admin/users` IT admin user list.
- `PATCH /api-admin/users/{user_id}/role` IT admin role/status update.
- Supports doctor department assignment via `DoctorProfile`.
- `GET /api-admin/audit-logs` last 500 logs.
- `GET /api-admin/stats` aggregate counters (active users, security events, total patients).

## Permission Classes

- `IsRole`: view must declare `allowed_roles`.
- `IsITAdmin`: strict IT admin gate.

## Important Behavior Notes

- `LoginSerializer` checks both username auth and email fallback.
- Suspended/inactive users are blocked from login.
- `UserSerializer` enriches role-specific fields:
- patient: `full_name`, `patient_id`
- doctor: `department_id`, `department_name`
