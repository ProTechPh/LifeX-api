# 05 - Clinic Queue and Visits

## Scope

Files:

- `clinic/models.py`
- `clinic/serializers.py`
- `clinic/services.py`
- `clinic/queue_views.py`
- `clinic/nurse_views.py`
- `clinic/doctor_views.py`

## Queue and Visit Models

- `Department`
- `DoctorProfile` (availability status and department)
- `QueueCounter` (daily per-doctor sequence)
- `QueueEntry` (patient journey state)
- `Vitals` (one-to-one with queue entry)
- `Visit` (one-to-one with queue entry, doctor notes and finalization state)

## Queue States

- `WaitingDoctorAssignment`
- `WaitingNurse`
- `ReadyForDoctor`
- `InConsultation`
- `Done`
- `NoShow`
- `Skipped`

## Queue Endpoints (`/queue/`)

- add queue: `POST /queue/add` (receptionist)
- assign waiting patient to doctor: `POST /queue/assign-next` (receptionist)
- doctor queue list: `GET /queue/doctor/{doctor_id}`
- doctor self queue: `GET /queue/doctor/me`
- waiting-for-assignment list: `GET /queue/waiting-assignment`
- mark no-show/skipped: `PATCH /queue/{queue_id}/status`
- nurse call-next: `POST /queue/{queue_id}/call-next`
- patient current queue: `GET /queue/me` (includes `people_ahead`)
- available doctors: `GET /queue/available-doctors`
- dashboard stats: `GET /queue/dashboard-stats`
- department CRUD: `/queue/departments/*` via DRF router

## Queue Number Allocation

- doctor-specific allocation uses `QueueCounter` + transaction lock.
- department-only pre-assignment uses count of today entries (`allocate_department_queue_number`).

## Nurse Endpoints (`/nurse/`)

- `POST /nurse/vitals` upsert vitals and marks queue `ReadyForDoctor`.
- `PATCH /nurse/queue/{queue_id}/ready-for-doctor` explicit status set.
- `PATCH /nurse/queue/{queue_id}/assign-doctor` assign/reassign doctor and renumber queue.

## Doctor Endpoints (`/doctor/`)

- `POST /doctor/visits/start`
- validates assignment/role/state
- creates or gets visit
- marks queue `InConsultation`
- updates doctor availability
- `PATCH /doctor/visits/{visit_id}` updates clinical fields
- `GET /doctor/visits/{visit_id}` role-dependent view
- `POST /doctor/visits/{visit_id}/finalize`
- marks visit final and queue done
- returns doctor to available
- records hash via `record_visit_hash`

## Critical Transaction Boundaries

- queue number increments are inside `transaction.atomic`.
- visit finalize updates multiple entities and triggers hash record.
- blockchain submission is decoupled from clinical finalization success.
