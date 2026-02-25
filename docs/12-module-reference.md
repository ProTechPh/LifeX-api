# 12 - Module and Code Map

## lifex_api

- `settings.py`: global config, env loading, DRF/JWT, Didit, face, blockchain settings.
- `urls.py`: top-level route composition.
- `middleware.py`: `UpdateLastActivityMiddleware`.
- `serializers.py`: shared `EmptySerializer`.

## accounts

- `models.py`: custom user model and manager.
- `serializers.py`: login, face, id-scan, password, user, role update serializers.
- `permissions.py`: `IsRole`, `IsITAdmin`.
- `views.py`: auth, me, admin users/logs/stats.
- `urls.py` and `admin_urls.py`: route groups.
- `management/commands/delete_user_data.py`: delete user and linked patient by email.

## patients

- `models.py`: `Patient`, `FaceEnrollment`, `IDScanLoginSession`.
- `serializers.py`: patient serializers and registration payload serializer.
- `permissions.py`: patient/clinical role constraints.
- `views.py`: patient detail/search/history, face enroll.
- `registration_views.py`: Didit registration start/status/callback/complete flow.
- `face.py`: image decode, embedding, challenge token, liveness + match flow.
- `liveness.py`: lightweight passive and active challenge checks.
- `id_scan.py`: Didit ID-scan login session and patient matching logic.
- `urls.py`, `registration_urls.py`, `face_urls.py`: route segmentation.

## clinic

- `models.py`: department, doctor profile, queue, vitals, visit entities.
- `serializers.py`: queue/vitals/visit serializers.
- `services.py`: queue number allocators.
- `queue_views.py`: receptionist queue ops + doctor list + dashboard stats.
- `nurse_views.py`: vitals and assignment operations.
- `doctor_views.py`: visit start/edit/finalize.
- `queue_urls.py`, `nurse_urls.py`, `doctor_urls.py`: route groups.

## integrations

- `models.py`: blockchain record table.
- `didit.py`: HTTP client wrapper for Didit API.
- `blockchain.py`: hash compute, record persistence, submit/verify logic.
- `web3_client.py`: smart contract interaction client.
- `views.py`: blockchain API endpoints.
- `urls.py`: blockchain routes.
- `management/commands/submit_to_blockchain.py`: submit pending records.
- `management/commands/verify_blockchain.py`: integrity verification command.

## audit

- `models.py`: audit log table.
- `utils.py`: `audit_log()` helper.
- `middleware.py`: automatically persists deferred audit info from request attrs.

## root scripts

- `seed_admin.py`, `seed_staff.py`, `seed_departments.py`: local bootstrap scripts.
- `deploy_contract.py`: compile/deploy contract and update `.env`.
- diagnostic scripts: `diagnose_contract.py`, `check_contract_functions.py`, `get_ganache_info.py`.

## tests

- app-local tests under each app `tests/` package.
- shared fixtures in root `conftest.py`.
