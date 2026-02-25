# 07 - Testing and Quality

## Test Framework

- `pytest`
- `pytest-django`
- DRF APIClient fixtures in root `conftest.py`
- coverage reports (`htmlcov`, `coverage.xml`)

## Config Source

- `pytest.ini` controls:
- test paths
- markers
- coverage settings
- ignored directories

## Test Organization

- `accounts/tests/*`
- `audit/tests/*`
- `patients/tests/*`
- `clinic/tests/*`
- `integrations/tests/*`

## Important Markers

- `unit`
- `integration`
- `slow`
- `face`
- `blockchain`

## Common Commands

Run all tests:

```bash
pytest
```

Run a suite:

```bash
pytest clinic/tests
pytest integrations/tests -m blockchain
```

Run one test file:

```bash
pytest patients/tests/test_registration.py
```

## Test Environment Notes

- Root fixtures set email backend to in-memory mailbox.
- Face thresholds are adjusted in test fixtures for stability.
- SQLite works for full suite in local/dev.

## Quality Controls

- JWT and role gates tested in account and endpoint tests.
- Queue and visit state transitions covered in clinic tests.
- blockchain hash integrity and smart-contract interaction covered in integrations tests.
