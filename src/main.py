# Cloud Functions entry points: `gcloud functions deploy <name> ...`
# The Flask app in index.py serves the same endpoints for local development
# and Cloud Run.
from endpoint import transfer


def transfer_backup(request):
    return transfer.transfer_backup(request)


def transfer_restore(request):
    return transfer.transfer_restore(request)
