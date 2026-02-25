# 13 - Operations Runbook

## Daily Dev Commands

Install:

```bash
pip install -r requirements.txt
```

Migrate:

```bash
python manage.py migrate
```

Run:

```bash
python manage.py runserver
```

Test:

```bash
pytest
```

## Initial Data Bootstrap

```bash
python seed_admin.py
python seed_staff.py
python seed_departments.py
```

## Audit and Admin

- audit records are created through explicit `audit_log()` calls and middleware-triggered deferred fields.
- IT admin can review logs via `GET /api-admin/audit-logs`.

## Blockchain Operations

Single submit API:

```bash
POST /blockchain/submit
{
  "visit_id": "..."
}
```

Batch submit command:

```bash
python manage.py submit_to_blockchain --batch-size 50
python manage.py submit_to_blockchain --dry-run
```

Verify command:

```bash
python manage.py verify_blockchain --visit-id <uuid>
python manage.py verify_blockchain --all --limit 100
```

## Contract Deployment (Ganache/local)

```bash
python deploy_contract.py
```

This script compiles contract, deploys, verifies basic methods, and writes `BLOCKCHAIN_CONTRACT_ADDRESS` into `.env`.

## SQLite-Only Local Mode

Use SQLite for local testing by setting:

- `DB_ENGINE=django.db.backends.sqlite3`
- `DB_NAME=db.sqlite3`

Then run migrations and tests.

## Incident Checklist

1. Capture failing endpoint payload and status code.
2. Check server logs and `AuditLog` entries for action trail.
3. Confirm role and permission classes for endpoint.
4. Validate dependent external service:
5. Didit API reachable and workflow IDs correct.
6. blockchain RPC reachable and contract/ABI aligned.
7. Reproduce with pytest target test or create regression test.
