import json
from pathlib import Path

import pytest

from transfer.payloads import make_transfer_request

OUTPUT_DIR = Path(__file__).resolve().parents[2] / "test_output"


@pytest.mark.integration
def test_backup_and_restore_round_trip(client):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    json_request = make_transfer_request()
    (OUTPUT_DIR / "test_backup_and_restore_round_trip_request.json").write_text(
        json.dumps(json_request, indent=2)
    )

    backup_response = client.post('/transfer_backup', json=json_request)
    (OUTPUT_DIR / "test_backup_and_restore_round_trip_backup_response.txt").write_text(
        f"status_code: {backup_response.status_code}\n"
        f"body: {backup_response.get_data(as_text=True)!r}\n"
    )
    assert not backup_response.is_json
    assert backup_response.status_code == 200

    restore_response = client.post('/transfer_restore', json={
        "code": json_request["code"],
    })
    (OUTPUT_DIR / "test_backup_and_restore_round_trip_restore_response.json").write_text(
        json.dumps(restore_response.get_json(), indent=2)
    )

    assert restore_response.is_json
    assert restore_response.json['transfer']["code"] == json_request["code"]
    assert restore_response.json['transfer']["settings"] == json_request["settings"]
    assert restore_response.json['transfer']["current"] == json_request["current"]
    assert restore_response.json['transfer']["previous"] == json_request["previous"]
    assert restore_response.json['transfer']["favourite"] == json_request["favourite"]
    assert restore_response.status_code == 200
