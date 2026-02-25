# LifeX API Developer Documentation

This is the full, separated documentation set for the `LifeX-api` backend.

## Start Here

1. [00 - Junior Onboarding (Basahin muna ito)](./00-junior-onboarding.md)
2. [00A - No-Code System Flow](./00a-no-code-flow.md)
3. [01 - System Overview](./01-system-overview.md)
4. [02 - Setup and Environment](./02-setup-and-env.md)
5. [10 - API Endpoint Reference](./10-api-reference.md)
6. [11 - Data Model Reference](./11-data-model-reference.md)
7. [12 - Module and Code Map](./12-module-reference.md)

## Domain Docs

1. [03 - Auth and Accounts](./03-auth-and-accounts.md)
2. [04 - Patients and Registration](./04-patients-and-registration.md)
3. [05 - Clinic Queue and Visits](./05-clinic-queue-and-visits.md)
4. [06 - Blockchain Integration](./06-blockchain-integration.md)

## Operations Docs

1. [07 - Testing and Quality](./07-testing-and-quality.md)
2. [08 - Troubleshooting](./08-troubleshooting.md)
3. [13 - Operations Runbook](./13-operations-runbook.md)
4. [14 - Request and Response Examples](./14-request-response-examples.md)
5. [09 - Changelog (2026-02-25)](./09-changelog-2026-02-25.md)

## Live API Docs

- OpenAPI schema JSON: `GET /schema/`
- Swagger UI: `GET /docs/`

## Routing Summary

- `auth/` -> login, tokens, profile, password, face login, ID-scan login
- `registration/` -> Didit-based patient onboarding
- `patients/` -> patient profile/search/history
- `face/` -> face enrollment
- `queue/` -> queue intake and assignment
- `nurse/` -> vitals and nurse actions
- `doctor/` -> visit lifecycle
- `api-admin/` -> IT admin operations
- `blockchain/` -> blockchain submit/verify/read
