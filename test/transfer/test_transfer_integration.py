import json
from pathlib import Path

import pytest

from transfer.payloads import make_transfer_request

OUTPUT_DIR = Path(__file__).resolve().parents[2] / "test_output"


@pytest.mark.integration
def test_backup_and_restore_round_trip(client):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    json_request = make_transfer_request()
    (OUTPUT_DIR / "request.json").write_text(
        json.dumps(json_request, indent=2)
    )

    backup_response = client.post('/transfer_backup', json=json_request)
    (OUTPUT_DIR / "response.txt").write_text(
        f"status_code: {backup_response.status_code}\n"
        f"body: {backup_response.get_data(as_text=True)!r}\n"
    )
    assert not backup_response.is_json
    assert backup_response.status_code == 200

    restore_request = {"code": json_request["code"]}
    (OUTPUT_DIR / "request.json").write_text(
        json.dumps(restore_request, indent=2)
    )
    restore_response = client.post('/transfer_restore', json=restore_request)
    (OUTPUT_DIR / "response.json").write_text(
        json.dumps(restore_response.get_json(), indent=2)
    )

    assert restore_response.is_json
    assert restore_response.json['transfer']["code"] == json_request["code"]
    assert restore_response.json['transfer']["settings"] == json_request["settings"]
    assert restore_response.json['transfer']["current"] == json_request["current"]
    assert restore_response.json['transfer']["previous"] == json_request["previous"]
    assert restore_response.json['transfer']["favourite"] == json_request["favourite"]
    assert restore_response.status_code == 200


@pytest.mark.integration
def test_large_backup_and_restore_round_trip(client):
    json_request = make_transfer_request(code="30000000e8")
    json_request["favourite"] = [
        {"digest": "bb4685f4", "navigation": 1}
        for _ in range(30000)
    ]
    assert len(json.dumps(json_request, separators=(',', ':')).encode('utf-8')) > 1048576

    backup_response = client.post('/transfer_backup', json=json_request)
    assert backup_response.status_code == 200

    restore_response = client.post('/transfer_restore', json={"code": json_request["code"]})
    assert restore_response.is_json
    transfer = restore_response.json['transfer']
    assert restore_response.status_code == 200
    assert transfer["code"] == json_request["code"]
    assert transfer["settings"] == json_request["settings"]
    assert transfer["current"] == json_request["current"]
    assert transfer["previous"] == json_request["previous"]
    assert transfer["favourite"] == json_request["favourite"]
