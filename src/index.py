import os

from flask import Flask, request

from endpoint.transfer import transfer_backup, transfer_restore

# Flask entry point for local development and Cloud Run. The deployable
# Cloud Functions entry points live in main.py.
app = Flask(__name__)


@app.route('/transfer_backup', methods=['POST'])
def gcp_transfer_backup():
    return transfer_backup(request)


@app.route('/transfer_restore', methods=['POST'])
def gcp_transfer_restore():
    return transfer_restore(request)


# localhost HTTP into remote Firestore in GCP
if __name__ == '__main__':
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "8080")))
