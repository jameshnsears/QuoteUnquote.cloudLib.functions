import logging
from datetime import UTC, datetime

from google.api_core import exceptions as google_exceptions
from google.cloud import firestore

from cloud.gcp.unable_to_send_exception import UnableToSendException

logger = logging.getLogger(__name__)

TRANSFER_COLLECTION = 'transfer_collection'

_client = None


def save_transfer(code, payload):
    logger.info("save_transfer: %s", code)
    document = {**payload, 'now': _utc_seconds()}
    _run(lambda: _transfer_collection().document(code).set(document))


def get_transfer(code):
    logger.info("get_transfer: %s", code)
    document = _run(lambda: _transfer_collection().document(code).get())
    if document.exists:
        return document.to_dict()
    return None


def _run(operation):
    try:
        return operation()
    except google_exceptions.GoogleAPIError as error:
        raise UnableToSendException(str(error)) from error


def _client_instance():
    global _client
    if _client is None:
        _client = firestore.Client()
    return _client


def _transfer_collection():
    return _client_instance().collection(TRANSFER_COLLECTION)


def _utc_seconds():
    return datetime.now(UTC).timestamp()
