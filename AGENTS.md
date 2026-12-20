# QuoteUnquote.cloudLib.functions Agent Guide

Standalone Python GCP backend for QuoteUnquote backup/restore. This directory is a git submodule checked out inside the Android repo's tree; it is not part of the Android Gradle build. Keep changes compatible with the Android app's transfer payload contract.

## Layout and entrypoints

- `src/main.py`: deployable Cloud Functions (`transfer_backup`, `transfer_restore`). Function names here must match the names in `.github/workflows/deploy-gcp-dev.yml` and `.github/workflows/deploy-gcp-prod.yml`.
- `src/index.py`: Flask app for local development/Cloud Run, used by all tests via `test/conftest.py` (`from index import app`). Add/change HTTP routes in both `main.py` and `index.py` as needed.
- `src/endpoint/transfer.py`: request validation, Firestore calls, and response shapes.
- `src/validation/`: `RequestValidation` (code CRC/retrieve schema) and `RequestValidationTransfer` (full backup schema).
- `src/cloud/gcp/gcp_firestore.py`: Firestore client in collection `transfer_collection`, document ID = `code`, saves payload plus `now` UTC timestamp. Tests monkeypatch `save_transfer`/`get_transfer`; do not use live Firestore in unit tests.
- `test/transfer/payloads.py`: shared backup payload factory; update it and the JSON schema together when the Android payload changes.

## Payload and response contract

- A valid `code` is exactly 10 chars: 8 arbitrary chars followed by the first 2 hex chars of `md5(code[:8])`.
- `POST /transfer_backup`: success returns HTTP 200 with an empty non-JSON body. Validation/Firestore errors return 400 `{"error": "JSON not valid", "reason": ...}`.
- `POST /transfer_restore`: success returns 200 `{"transfer": {...}, "error": "", "reason": ""}`. Errors return 400 with the same keys plus `"transfer": {}`. Preserve these shapes; the Android client depends on them.
- `src/validation/request_validation_transfer.py` omits `additionalProperties: false`, so new optional payload fields may pass, but anything in `required` (and the nested `settings`/`appearance`/`schedule` requirements) must stay in sync with the Android app and test payloads.

## Tests and static checks

Use the existing `.venv` (Python 3.14) or recreate it with `bin/mkvenv.sh`:

```sh
.venv/bin/pytest -m "not integration"          # local unit tests, no credentials
.venv/bin/pytest -m integration                # live Firestore; needs GOOGLE_APPLICATION_CREDENTIALS
.venv/bin/pytest test/transfer/test_transfer.py -k test_valid_backup_request
```

- `pyproject.toml` sets `pythonpath = ["src", "test"]`, which is why tests import `index`, `cloud`, `validation`, and `transfer.payloads` without installation.
- CI (`deploy-gcp-dev.yml`) runs `flake8 src test` with `setup.cfg` rules (E501 ignored, `max-complexity = 6`), then `ruff check .` separately from `src` and `test` using default ruff rules. Run both to match CI.
- CI unit tests run on Python 3.14.4 despite the deployed Cloud Functions runtime and dependency lock generation using Python 3.12.

## Dependencies, credentials, deployment

- Runtime and test deps are fully pinned with hashes and installed with `--require-hashes`; never hand-edit `src/requirements.txt` or `requirements-test.txt`. Edit `src/requirements.in` / `requirements-test.in` and regenerate with pip-tools 7.7.0 on Python 3.12 as documented in `README.md`.
- Service-account files are gitignored (`config/*.json`); `.gpg` files are intentional encrypted secrets. Do not commit decrypted credentials. Local Flask server needs `GOOGLE_APPLICATION_CREDENTIALS=config/dev-service-account.json`; run from `src/` (or with `PYTHONPATH=src`) so imports resolve.
- `deploy-gcp-dev.yml` runs on every push (and on pull requests, where the deployment jobs are skipped): static analysis, unit tests, a dev deploy, and a live dev smoke test (random code written to Firestore, then cleaned up). A push to `main` additionally triggers `deploy-gcp-prod.yml` via `workflow_run` once the dev workflow succeeds, which deploys production and runs a production smoke test. `deploy-gcp-prod.yml` can also be dispatched manually. There is no separate release step.
- `test_data/transfer_backup_request.json` is the local curl/smoke-test template; CI copies and rewrites its `code` in a temp file rather than editing the repo file.
