# 02 - Setup and Environment

## Requirements

- Python 3.11+
- PostgreSQL (or SQLite for local testing)
- Optional for full features:
- Ganache or compatible EVM node
- Didit credentials
- Face dependencies (`insightface`, `onnxruntime`, `opencv`)

## Install

```bash
pip install -r requirements.txt
```

## Run Migrations

```bash
python manage.py migrate
```

## Create Initial Accounts

```bash
python seed_admin.py
python seed_staff.py
python seed_departments.py
```

## Start Server

```bash
python manage.py runserver
```

## Core Environment Variables

### Django and DB

- `DJANGO_SECRET_KEY`
- `DJANGO_DEBUG`
- `DJANGO_ALLOWED_HOSTS`
- `DB_ENGINE` (default is PostgreSQL engine string)
- `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`
- `TIME_ZONE`

### Auth and Security

- `JWT_ACCESS_MINUTES`
- `JWT_REFRESH_DAYS`
- `FIELD_ENCRYPTION_KEY` (required for encrypted model fields)

### Email

- `EMAIL_BACKEND`
- `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`
- `EMAIL_USE_TLS`
- `DEFAULT_FROM_EMAIL`

### Didit

- `DIDIT_API_KEY`
- `DIDIT_WORKFLOW_ID`
- `DIDIT_CALLBACK_URL`
- `DIDIT_BASE_URL`
- `DIDIT_LOGIN_WORKFLOW_ID`
- `ID_SCAN_LOGIN_CALLBACK_URL`
- `ID_SCAN_SESSION_EXPIRY_MINUTES`

### Face Login

- `FACE_MATCH_THRESHOLD`
- `FACE_CHALLENGE_EXP_SECONDS`
- `FACE_MAX_FAILED_ATTEMPTS`
- `FACE_FAILED_WINDOW_MINUTES`
- `FACE_LOCKOUT_MINUTES`

### Blockchain

- `BLOCKCHAIN_ENABLED`
- `BLOCKCHAIN_AUTO_SUBMIT`
- `BLOCKCHAIN_WAIT_FOR_RECEIPT`
- `BLOCKCHAIN_RPC_URL`
- `BLOCKCHAIN_CONTRACT_ADDRESS`
- `BLOCKCHAIN_PRIVATE_KEY`

## Notes

- `.env.example` contains legacy keys not directly used by current `settings.py`; treat `lifex_api/settings.py` as source of truth.
- For tests, SQLite is commonly used and works with current suite.
