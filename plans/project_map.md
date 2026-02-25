# LifeX Project Map

This document maps frontend features to their corresponding backend logic to help you navigate the codebase quickly.

## 1. Authentication & Accounts
**Feature**: Login, Registration, User Roles (Doctor, Nurse, Patient, Admin)

| Stack | Location | Key Files / Description |
| :--- | :--- | :--- |
| **Frontend** | Pages | `src/pages/auth/` (Login.tsx, Register.tsx) |
| | API | `src/api/auth.ts` |
| **Backend** | App | `LifeX-api/accounts/` |
| | Models | `accounts/models.py` (User model) |
| | Views | `accounts/views.py` (Auth logic) |
| | URLs | `accounts/urls.py` |

---

## 2. Clinic Operations (Queue & Visits)
**Feature**: Visual queue management, starting visits, doctor/nurse dashboards.

| Stack | Location | Key Files / Description |
| :--- | :--- | :--- |
| **Frontend** | Pages | `src/pages/doctor/` (DoctorDashboard.tsx) <br> `src/pages/nurse/` (NurseDashboard.tsx) <br> `src/pages/reception/` (Queue management) |
| | API | `src/api/queue.ts` (Queue CRUD) <br> `src/api/visits.ts` (Visit logic) <br> `src/api/nurse.ts` |
| **Backend** | App | `LifeX-api/clinic/` |
| | Models | `clinic/models.py` (QueueEntry, Visit, etc.) |
| | Views | `clinic/queue_views.py` (Queue logic, add/remove/move) <br> `clinic/doctor_views.py` (Doctor actions) <br> `clinic/nurse_views.py` (Nurse actions) |

---

## 3. Patient Management & Biometrics
**Feature**: Patient registration, Face Recognition, ID Scanning (OCR).

| Stack | Location | Key Files / Description |
| :--- | :--- | :--- |
| **Frontend** | Pages | `src/pages/patient/` (PatientDashboard.tsx, Registration) |
| | API | `src/api/patients.ts` |
| **Backend** | App | `LifeX-api/patients/` |
| | Models | `patients/models.py` (PatientProfile, Biometrics) |
| | Views | `patients/registration_views.py` (Registration flows) <br> `patients/views.py` (General patient endpoints) |
| | Logic | `patients/face.py` (Face recognition logic) <br> `patients/id_scan.py` (OCR/ID scanning logic) <br> `patients/liveness.py` (Liveness detection) |

---

## 4. Integrations (Blockchain & Didit)
**Feature**: Smart contract interactions, Decentralized Identity.

| Stack | Location | Key Files / Description |
| :--- | :--- | :--- |
| **Frontend** | API | Calls are likely integrated into `auth.ts` or specific feature APIs. |
| **Backend** | App | `LifeX-api/integrations/` |
| | Logic | `integrations/blockchain.py` <br> `integrations/web3_client.py` <br> `integrations/didit.py` |

---

## 5. Admin & System
**Feature**: System configuration, user management.

| Stack | Location | Key Files / Description |
| :--- | :--- | :--- |
| **Frontend** | Pages | `src/pages/admin/` |
| | API | `src/api/admin.ts` |
| **Backend** | App | `LifeX-api/accounts/` (User management) <br> `LifeX-api/audit/` (Logs) |
| | Files | `accounts/admin.py` |

## Quick Tips
- **Backend Entry Point**: `LifeX-api/lifex_api/urls.py` directs traffic to the specific apps.
- **Frontend Entry Point**: `src/main.tsx` -> `src/App.tsx` (Route definitions).
