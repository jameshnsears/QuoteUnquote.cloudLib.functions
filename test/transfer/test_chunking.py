import pytest

from cloud.gcp.chunking import (
    TransferAssemblyException,
    assemble_payload,
    serialize_payload,
    split_payload,
)
from transfer.payloads import make_transfer_request

MAX_CHUNK_BYTES = 4096


def test_small_payload_single_chunk_round_trip():
    payload = make_transfer_request()

    chunks, metadata = split_payload(payload, MAX_CHUNK_BYTES)

    assert len(chunks) == 1
    assert metadata['chunk_count'] == 1
    assert metadata['total_bytes'] == len(serialize_payload(payload))
    assert assemble_payload(chunks, metadata) == payload


def test_payload_at_exact_chunk_boundary_stays_single_chunk():
    payload = _payload_with_serialized_size(MAX_CHUNK_BYTES)

    chunks, metadata = split_payload(payload, MAX_CHUNK_BYTES)

    assert metadata['chunk_count'] == 1
    assert assemble_payload(chunks, metadata) == payload


def test_large_payload_splits_and_round_trips():
    payload = _payload_with_serialized_size(MAX_CHUNK_BYTES * 5 + 17)

    chunks, metadata = split_payload(payload, MAX_CHUNK_BYTES)

    assert metadata['chunk_count'] == 6
    assert all(len(chunk) <= MAX_CHUNK_BYTES for chunk in chunks)
    assert assemble_payload(chunks, metadata) == payload


def test_multibyte_utf8_content_round_trips():
    payload = make_transfer_request(code="qski!$£90d")
    payload["settings"][0]["quotations"]["CONTENT_SEARCH_TEXT"] = "£€日本語" * 300

    chunks, metadata = split_payload(payload, MAX_CHUNK_BYTES)

    assert metadata['chunk_count'] > 1
    assert assemble_payload(chunks, metadata) == payload


def test_assemble_detects_missing_chunk():
    payload = make_transfer_request()
    chunks, metadata = split_payload(payload, 100)

    with pytest.raises(TransferAssemblyException, match='chunk count mismatch'):
        assemble_payload(chunks[:-1], metadata)


def test_assemble_detects_corrupted_chunk():
    payload = make_transfer_request()
    chunks, metadata = split_payload(payload, 100)
    corrupted = [bytes([chunks[0][0] ^ 0x01]) + chunks[0][1:], *chunks[1:]]

    with pytest.raises(TransferAssemblyException, match='md5 mismatch'):
        assemble_payload(corrupted, metadata)


def _payload_with_serialized_size(size):
    payload = make_transfer_request()
    base_size = len(serialize_payload(payload))
    padding = size - base_size
    if padding <= 0:
        raise ValueError("requested size too small")
    payload["settings"][1]["quotations"]["CONTENT_SEARCH_TEXT"] = "a" * padding
    assert len(serialize_payload(payload)) == size
    return payload
