import logging
import uuid
from datetime import UTC, datetime

from google.api_core import exceptions as google_exceptions
from google.cloud import firestore

from cloud.gcp.chunking import TransferAssemblyException, assemble_payload, split_payload
from cloud.gcp.unable_to_send_exception import UnableToSendException

logger = logging.getLogger(__name__)

TRANSFER_COLLECTION = 'transfer_collection'
CHUNKS_COLLECTION = 'chunks'
CHUNK_SIZE_BYTES = 768 * 1024
FORMAT_VERSION = 2
ASSEMBLY_ATTEMPTS = 2

_client = None


def save_transfer(code, payload):
    logger.info("save_transfer: %s", code)
    now = _utc_seconds()
    chunks, metadata = split_payload(payload, CHUNK_SIZE_BYTES)
    if metadata['chunk_count'] <= 1:
        document = {**payload, 'now': now}
        _run(lambda: _save_single(code, document))
        return

    generation = uuid.uuid4().hex
    marker = {
        **metadata,
        'chunked': True,
        'format_version': FORMAT_VERSION,
        'generation': generation,
        'now': now,
    }
    _run(lambda: _save_chunked(code, generation, chunks, marker))


def get_transfer(code):
    logger.info("get_transfer: %s", code)
    return _run(lambda: _load_transfer(code))


def _save_single(code, document):
    _marker_document(code).set(document)
    _cleanup_stale_chunks(code, None)


def _save_chunked(code, generation, chunks, marker):
    chunks_collection = _chunks_collection(code)
    for index, chunk in enumerate(chunks):
        chunks_collection.document(_chunk_document_id(generation, index)).set({
            'generation': generation,
            'index': index,
            'data': chunk,
        })
    _marker_document(code).set(marker)
    _cleanup_stale_chunks(code, generation)


def _cleanup_stale_chunks(code, active_generation):
    try:
        current = _marker_document(code).get()
        if not current.exists or not _is_active_marker(current.to_dict(), active_generation):
            return
        for snapshot in _chunks_collection(code).stream():
            if snapshot.to_dict().get('generation') != active_generation:
                snapshot.reference.delete()
    except google_exceptions.GoogleAPIError as error:
        logger.warning("save_transfer: unable to clean stale chunks for %s: %s", code, error)


def _is_active_marker(marker, active_generation):
    if active_generation is None:
        return not marker.get('chunked')
    return marker.get('generation') == active_generation


def _load_transfer(code):
    for _ in range(ASSEMBLY_ATTEMPTS):
        document = _marker_document(code).get()
        if not document.exists:
            return None
        stored = document.to_dict()
        if not stored.get('chunked'):
            return stored
        payload = _assemble_chunked_transfer(code, stored)
        if payload is not None:
            return payload
    logger.warning("get_transfer: unable to assemble %s", code)
    return None


def _assemble_chunked_transfer(code, marker):
    try:
        chunks = _read_chunks(code, marker)
        payload = assemble_payload(chunks, marker)
    except (TransferAssemblyException, KeyError, TypeError) as error:
        logger.info("get_transfer: assembly attempt for %s failed: %s", code, error)
        return None
    payload['now'] = marker.get('now')
    return payload


def _read_chunks(code, marker):
    chunks_collection = _chunks_collection(code)
    generation = marker.get('generation')
    if not generation:
        return _read_legacy_chunks(chunks_collection)
    chunk_count = marker['chunk_count']
    references = [
        chunks_collection.document(_chunk_document_id(generation, index))
        for index in range(chunk_count)
    ]
    snapshots = list(_client_instance().get_all(references))
    by_id = {snapshot.id: snapshot for snapshot in snapshots if snapshot.exists}
    return [_chunk_bytes(by_id, generation, index) for index in range(chunk_count)]


def _chunk_bytes(by_id, generation, index):
    snapshot = by_id.get(_chunk_document_id(generation, index))
    if snapshot is None:
        raise TransferAssemblyException('missing chunk')
    return snapshot.to_dict().get('data', b'')


def _read_legacy_chunks(chunks_collection):
    snapshots = list(chunks_collection.stream())
    stored = [
        chunk
        for chunk in (_legacy_chunk(snapshot) for snapshot in snapshots)
        if chunk is not None
    ]
    stored.sort(key=_stored_index)
    return [chunk.get('data', b'') for chunk in stored]


def _legacy_chunk(snapshot):
    chunk = snapshot.to_dict()
    if chunk.get('generation'):
        return None
    return chunk


def _stored_index(chunk):
    index = chunk.get('index')
    if isinstance(index, int):
        return index
    return -1


def _chunk_document_id(generation, index):
    return f'{generation}-{index:06d}'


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


def _marker_document(code):
    return _transfer_collection().document(code)


def _chunks_collection(code):
    return _marker_document(code).collection(CHUNKS_COLLECTION)


def _utc_seconds():
    return datetime.now(UTC).timestamp()
