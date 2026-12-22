import copy

from cloud.gcp import gcp_firestore
from cloud.gcp.chunking import split_payload
from transfer.payloads import make_transfer_request


class _FakeClient:
    def __init__(self):
        self._store = {}

    def collection(self, name):
        return _FakeCollection(self, (name,))

    def get_all(self, references):
        return [reference.get() for reference in references]

    def _get(self, path):
        return self._store.get(path)

    def _set(self, path, data):
        self._store[path] = copy.deepcopy(data)

    def _delete(self, path):
        self._store.pop(path, None)

    def _children(self, collection_path):
        depth = len(collection_path) + 1
        return {
            path[-1]: data
            for path, data in self._store.items()
            if len(path) == depth and path[:-1] == collection_path
        }


class _FakeCollection:
    def __init__(self, client, path):
        self._client = client
        self._path = path

    def document(self, document_id):
        return _FakeDocument(self._client, self._path + (document_id,))

    def stream(self):
        children = self._client._children(self._path)
        for document_id, data in sorted(children.items()):
            path = self._path + (document_id,)
            yield _FakeSnapshot(document_id, data, _FakeDocument(self._client, path))


class _FakeDocument:
    def __init__(self, client, path):
        self._client = client
        self._path = path

    def get(self):
        return _FakeSnapshot(self._path[-1], self._client._get(self._path), self)

    def set(self, data):
        self._client._set(self._path, data)

    def delete(self):
        self._client._delete(self._path)

    def collection(self, name):
        return _FakeCollection(self._client, self._path + (name,))


class _FakeSnapshot:
    def __init__(self, document_id, data, reference):
        self.id = document_id
        self._data = copy.deepcopy(data) if data is not None else None
        self.reference = reference

    @property
    def exists(self):
        return self._data is not None

    def to_dict(self):
        return copy.deepcopy(self._data)


def _large_request(favourite_count):
    payload = make_transfer_request()
    payload["favourite"] = [
        {"digest": "bb4685f4", "navigation": 1}
        for _ in range(favourite_count)
    ]
    return payload


def _use_fake_client(monkeypatch):
    fake = _FakeClient()
    monkeypatch.setattr(gcp_firestore, '_client_instance', lambda: fake)
    return fake


def test_small_payload_stored_in_single_document(monkeypatch):
    fake = _use_fake_client(monkeypatch)
    payload = make_transfer_request()

    gcp_firestore.save_transfer(payload["code"], payload)

    stored = fake._store[("transfer_collection", payload["code"])]
    assert 'chunked' not in stored
    assert stored["now"] is not None
    assert gcp_firestore.get_transfer(payload["code"]) == stored


def test_large_payload_is_chunked_and_restored(monkeypatch):
    fake = _use_fake_client(monkeypatch)
    payload = _large_request(favourite_count=30000)
    assert len(split_payload(payload, gcp_firestore.CHUNK_SIZE_BYTES)[0]) > 1

    gcp_firestore.save_transfer(payload["code"], payload)

    marker = fake._store[("transfer_collection", payload["code"])]
    assert marker["chunked"] is True
    assert marker["format_version"] == gcp_firestore.FORMAT_VERSION
    assert marker["generation"]
    assert marker["chunk_count"] > 1
    chunks = fake._children(("transfer_collection", payload["code"], "chunks"))
    assert len(chunks) == marker["chunk_count"]
    assert all(chunk_id.startswith(marker["generation"]) for chunk_id in chunks)

    restored = gcp_firestore.get_transfer(payload["code"])
    assert {key: restored[key] for key in payload} == payload
    assert restored["now"] == marker["now"]


def test_smaller_backup_removes_stale_chunks(monkeypatch):
    fake = _use_fake_client(monkeypatch)
    large = _large_request(favourite_count=45000)
    smaller = _large_request(favourite_count=30000)

    gcp_firestore.save_transfer(large["code"], large)
    old_generation = fake._store[("transfer_collection", large["code"])]["generation"]
    old_count = fake._store[("transfer_collection", large["code"])]["chunk_count"]
    gcp_firestore.save_transfer(smaller["code"], smaller)
    marker = fake._store[("transfer_collection", smaller["code"])]
    new_count = marker["chunk_count"]

    assert new_count < old_count
    assert marker["generation"] != old_generation
    chunks = fake._children(("transfer_collection", smaller["code"], "chunks"))
    assert len(chunks) == new_count
    assert all(chunk_id.startswith(marker["generation"]) for chunk_id in chunks)
    restored = gcp_firestore.get_transfer(smaller["code"])
    assert {key: restored[key] for key in smaller} == smaller


def test_single_document_backup_removes_stale_chunks(monkeypatch):
    fake = _use_fake_client(monkeypatch)
    large = _large_request(favourite_count=30000)
    small = make_transfer_request()

    gcp_firestore.save_transfer(large["code"], large)
    gcp_firestore.save_transfer(large["code"], small)

    assert fake._children(("transfer_collection", large["code"], "chunks")) == {}
    restored = gcp_firestore.get_transfer(large["code"])
    assert {key: restored[key] for key in small} == small


def test_legacy_chunked_transfer_without_generation_is_restored(monkeypatch):
    fake = _use_fake_client(monkeypatch)
    payload = _large_request(favourite_count=30000)
    chunks, metadata = split_payload(payload, gcp_firestore.CHUNK_SIZE_BYTES)
    code = payload["code"]
    fake._store[("transfer_collection", code)] = {
        **metadata, "chunked": True, "now": 123.0,
    }
    for index, chunk in enumerate(chunks):
        fake._store[("transfer_collection", code, "chunks", f"{index:06d}")] = {
            "index": index, "data": chunk,
        }

    restored = gcp_firestore.get_transfer(code)
    assert {key: restored[key] for key in payload} == payload
    assert restored["now"] == 123.0


def test_corrupted_chunk_returns_none(monkeypatch):
    fake = _use_fake_client(monkeypatch)
    payload = _large_request(favourite_count=30000)
    gcp_firestore.save_transfer(payload["code"], payload)
    chunk_path = _first_chunk_path(fake, payload["code"])
    fake._store[chunk_path]["data"] = b'{"corrupted": true}'

    assert gcp_firestore.get_transfer(payload["code"]) is None


def test_missing_chunk_returns_none(monkeypatch):
    fake = _use_fake_client(monkeypatch)
    payload = _large_request(favourite_count=30000)
    gcp_firestore.save_transfer(payload["code"], payload)
    fake._delete(_first_chunk_path(fake, payload["code"]))

    assert gcp_firestore.get_transfer(payload["code"]) is None


def _first_chunk_path(fake, code):
    chunks = fake._children(("transfer_collection", code, "chunks"))
    chunk_id = sorted(chunks)[0]
    return ("transfer_collection", code, "chunks", chunk_id)
