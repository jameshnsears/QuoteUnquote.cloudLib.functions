import pytest

from transfer.payloads import make_transfer_request


@pytest.mark.integration
def test_backup_and_restore_round_trip(client):
    json_request = make_transfer_request()

    backup_response = client.post('/transfer_backup', json=json_request)
    assert not backup_response.is_json
    assert backup_response.status_code == 200

    restore_response = client.post('/transfer_restore', json={
        "code": json_request["code"],
    })

    assert restore_response.is_json
    assert restore_response.json['transfer']["code"] == json_request["code"]
    assert restore_response.json['transfer']["settings"] == json_request["settings"]
    assert restore_response.json['transfer']["current"] == json_request["current"]
    assert restore_response.json['transfer']["previous"] == json_request["previous"]
    assert restore_response.json['transfer']["favourite"] == json_request["favourite"]
    assert restore_response.status_code == 200
