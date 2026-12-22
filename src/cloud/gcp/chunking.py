import hashlib
import json


class TransferAssemblyException(Exception):
    pass


def serialize_payload(payload):
    return json.dumps(payload, separators=(',', ':')).encode('utf-8')


def split_payload(payload, max_chunk_bytes):
    data = serialize_payload(payload)
    chunks = [
        data[offset:offset + max_chunk_bytes]
        for offset in range(0, len(data), max_chunk_bytes)
    ]
    metadata = {
        'chunk_count': len(chunks),
        'total_bytes': len(data),
        'md5': hashlib.md5(data).hexdigest(),
    }
    return chunks, metadata


def assemble_payload(chunks, metadata):
    if len(chunks) != metadata.get('chunk_count'):
        raise TransferAssemblyException('chunk count mismatch')
    data = b''.join(chunks)
    if len(data) != metadata.get('total_bytes'):
        raise TransferAssemblyException('total bytes mismatch')
    if hashlib.md5(data).hexdigest() != metadata.get('md5'):
        raise TransferAssemblyException('md5 mismatch')
    try:
        return json.loads(data.decode('utf-8'))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise TransferAssemblyException(str(error)) from error
