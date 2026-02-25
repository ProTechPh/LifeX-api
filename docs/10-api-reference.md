# 10 - API Endpoint Reference

Tip for junior devs:

- `401` usually means missing/expired token.
- `403` usually means role is not allowed.
- `400` usually means missing or invalid input fields.
- `404` usually means wrong ID or record not found.

## Global

- `GET /schema/` OpenAPI schema
- `GET /docs/` Swagger UI

## Auth (`/auth`)

- `GET /auth/me` authenticated user profile
- `PATCH /auth/me` update own profile
- `POST /auth/login` username/email login
- `POST /auth/refresh` refresh token
- `POST /auth/face-challenge` face challenge token
- `POST /auth/face-login` face login with frames
- `POST /auth/id-scan/initiate` create Didit login session
- `POST /auth/id-scan/login` finalize ID-scan login
- `POST /auth/set-password` set password with uid/token
- `POST /auth/send-set-password` send set-password email

## Registration (`/registration`)

- `POST /registration/start-didit`
- `GET /registration/didit-callback`
- `GET /registration/didit-status?session_id=...`
- `POST /registration/complete`

## Patients (`/patients`)

- `GET /patients/me`
- `GET /patients/search?query=...` (or `q`)
- `GET /patients/{patient_id}`
- `GET /patients/{patient_id}/history`

## Face (`/face`)

- `POST /face/enroll`

## Queue (`/queue`)

- `POST /queue/add`
- `POST /queue/assign-next`
- `GET /queue/doctor/me`
- `GET /queue/doctor/{doctor_id}`
- `GET /queue/waiting-assignment`
- `PATCH /queue/{queue_id}/status`
- `POST /queue/{queue_id}/call-next`
- `GET /queue/me`
- `GET /queue/available-doctors`
- `GET /queue/dashboard-stats`
- `GET|POST /queue/departments/`
- `GET|PATCH|DELETE /queue/departments/{id}/`

## Nurse (`/nurse`)

- `POST /nurse/vitals`
- `PATCH /nurse/queue/{queue_id}/ready-for-doctor`
- `PATCH /nurse/queue/{queue_id}/assign-doctor`

## Doctor (`/doctor`)

- `POST /doctor/visits/start`
- `GET /doctor/visits/{visit_id}`
- `PATCH /doctor/visits/{visit_id}`
- `POST /doctor/visits/{visit_id}/finalize`

## Admin (`/api-admin`)

- `GET /api-admin/users`
- `PATCH /api-admin/users/{user_id}/role`
- `GET /api-admin/audit-logs`
- `GET /api-admin/stats`

## Blockchain (`/blockchain`)

- `POST /blockchain/record-visit-hash`
- `POST /blockchain/submit`
- `POST /blockchain/submit-batch`
- `GET /blockchain/verify?visit_id=...`
- `GET /blockchain/record?visit_id=...`

## AuthZ Summary by Role

- Patient: self profile, own history/visits, queue me, face enroll self, blockchain verify/read own visit.
- Receptionist: queue intake/assignment, patient search/history, send set-password.
- Nurse: queue + vitals + doctor assignment.
- Doctor: queue view, visit start/update/finalize, patient history/detail.
- IT Admin: user/role admin, audit/stats, blockchain admin actions.

Detailed payload samples:

- see `docs/14-request-response-examples.md`
