# GCP Functions & (optional) Cloud Run

[![codecov](https://codecov.io/gh/jameshnsears/QuoteUnquote.cloudLib.functions/branch/main/graph/badge.svg?token=jc55AxH2ry)](https://codecov.io/gh/jameshnsears/QuoteUnquote.cloudLib.functions) [![deploy-gcp-dev](https://github.com/jameshnsears/QuoteUnquote.cloudLib.functions/actions/workflows/deploy-gcp-dev.yml/badge.svg)](https://github.com/jameshnsears/QuoteUnquote.cloudLib.functions/actions/workflows/deploy-gcp-dev.yml) [![deploy-gcp-prod](https://github.com/jameshnsears/QuoteUnquote.cloudLib.functions/actions/workflows/deploy-gcp-prod.yml/badge.svg)](https://github.com/jameshnsears/QuoteUnquote.cloudLib.functions/actions/workflows/deploy-gcp-prod.yml)

NOTE: overlap between:

* <https://console.cloud.google.com/home/dashboard>
* <https://console.firebase.google.com>

## 1. Install GCP cli locally

---

## 2. In GCP dashboard

* create Project

### 2.1. Create Firestore instance

* Create Firestore
    * Native mode instance
    * eur3 (multi region)
    * transfer_collection

### 2.2. Create Service Account

* create Service Account with roles:
    * Cloud Functions Admin
    * Firebase Admin SDK Administrator Service Agent
    * Service Account Token Creator
    * Service Account User
    * Logs Writer
* export JSON key of Service Account

---

## 3. In cli, for project, do one off tasks

```text
gcloud init

gcloud services enable cloudfunctions.googleapis.com

gcloud services enable cloudbuild.googleapis.com

gcloud services enable logging.googleapis.com
```

---

## 4. GitHub Secret - GOOGLE_APPLICATION_CREDENTIALS

* base64 config/dev-service-account.json

---

## 5. Test - ubuntu 26.06

```
.venv/bin/pytest -m "not integration"
.venv/bin/pytest -m integration   # requires GOOGLE_APPLICATION_CREDENTIALS
```

### 5.1. pycharm

* extract config/*.gpg files
* run 'pytest gcp dev'

### 5.2. Regenerate dependency locks

Runtime and test dependencies are fully pinned with hashes using pip-tools 7.7.0. Regenerate them with Python 3.12 (matching the Cloud Functions runtime):

```text
pip install pip-tools==7.7.0
cd src
pip-compile --generate-hashes --strip-extras --output-file=requirements.txt requirements.in
cd ..
pip-compile --generate-hashes --strip-extras --output-file=requirements-test.txt requirements-test.in
```

### 5.3. curl - localhost HTTP into remote Firestore in GCP

* NOTE: integration test, of remote functions HTTP, in GitHub workflow

run 'index gcp dev'

```text
export GOOGLE_APPLICATION_CREDENTIALS=config/dev-service-account.json

curl -v -X POST \
  http://127.0.0.1:8080/transfer_backup \
  -H "Content-Type:application/json" \
  --data-binary "@test_data/transfer_backup_request.json"

curl -v -X POST \
  http://127.0.0.1:8080/transfer_restore \
  -H "Content-Type:application/json" \
  -d '{"code": "500000008b"}'
```

---

## 6. Deployment: Cloud Functions in GCP

* visit GCP instance in config/dev-service-account.json
    * <https://console.cloud.google.com/home/dashboard>
* see: deploy-gcp-dev.yml (dev) and deploy-gcp-prod.yml (production)

```text
cd src
cp ../config/dev-service-account.json .
```
