# 08 - Troubleshooting

## Auth Issues

Problem: `Invalid credentials`

- confirm user exists and password is set
- if login by email fails, verify linked username login also works
- confirm `status != suspended` and `is_active=True`

Problem: `User is inactive`

- check `accounts_user.status` and `is_active`

## Didit/Registration Issues

Problem: `Didit not configured`

- set `DIDIT_API_KEY`, `DIDIT_WORKFLOW_ID`, `DIDIT_CALLBACK_URL`

Problem: registration fails with duplicate

- system blocks same demographics (name + DOB) across patients
- verify if patient already exists before retrying

## Face Login Issues

Problem: `Invalid or expired challenge token`

- get a new token from `/auth/face-challenge`
- complete login within `FACE_CHALLENGE_EXP_SECONDS`

Problem: `No matching face found`

- ensure patient is enrolled via `/face/enroll`
- check `FACE_MATCH_THRESHOLD` and image quality

Problem: false liveness failures

- verify lighting and frame differences
- inspect thresholds in `patients/liveness.py`

## Queue/Visit Issues

Problem: cannot start visit due to status

- valid start states are:
- `ReadyForDoctor`
- `WaitingNurse`
- `InConsultation`
- `WaitingDoctorAssignment`

Problem: doctor forbidden on visit

- check queue assignment and doctor profile linkage

## Blockchain Issues

Problem: submit endpoint returns disabled/failed

- set `BLOCKCHAIN_ENABLED=true`
- verify `BLOCKCHAIN_RPC_URL`, `BLOCKCHAIN_CONTRACT_ADDRESS`, `BLOCKCHAIN_PRIVATE_KEY`

Problem: ABI not found

- ensure `contracts/LifeXMedicalRecords.abi.json` exists
- regenerate by deploy script if missing

Problem: verify says hash mismatch

- local visit data changed after hash creation
- investigate update history in audit logs and visit edits
