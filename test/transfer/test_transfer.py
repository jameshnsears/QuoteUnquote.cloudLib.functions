from unittest.mock import Mock

from cloud.gcp import gcp_firestore
from cloud.gcp.unable_to_send_exception import UnableToSendException
from transfer.payloads import make_transfer_request
from validation.request_validation_transfer import RequestValidationTransfer


def test_valid_backup_request(client, monkeypatch):
    save_transfer = Mock()
    monkeypatch.setattr(gcp_firestore, 'save_transfer', save_transfer)
    json_request = make_transfer_request()

    response = client.post('/transfer_backup', json=json_request)

    assert not response.is_json
    assert response.status_code == 200
    save_transfer.assert_called_once_with(json_request["code"], json_request)


def test_invalid_code_backup_request(client, monkeypatch):
    save_transfer = Mock()
    monkeypatch.setattr(gcp_firestore, 'save_transfer', save_transfer)

    response = client.post('/transfer_backup', json=make_transfer_request(code="0123456789"))

    assert response.json['error'] == RequestValidationTransfer.RESPONSE_ERROR_JSON_NOT_VALID
    assert response.json['reason'] == RequestValidationTransfer.RESPONSE_REASON_CRC_FAIL
    assert response.status_code == 400
    save_transfer.assert_not_called()


def test_json_not_sent_backup_request(client, monkeypatch):
    save_transfer = Mock()
    monkeypatch.setattr(gcp_firestore, 'save_transfer', save_transfer)

    response = client.post('/transfer_backup')

    assert response.json['error'] == RequestValidationTransfer.RESPONSE_ERROR_JSON_NOT_VALID
    assert response.json['reason'] == RequestValidationTransfer.RESPONSE_REASON_NO_JSON
    assert response.status_code == 400
    save_transfer.assert_not_called()


def test_unable_to_send_backup_request(client, monkeypatch):
    monkeypatch.setattr(gcp_firestore, 'save_transfer',
                        Mock(side_effect=UnableToSendException('firestore down')))

    response = client.post('/transfer_backup', json=make_transfer_request())

    assert response.json['error'] == RequestValidationTransfer.RESPONSE_ERROR_JSON_NOT_VALID
    assert response.json['reason'] == 'firestore down'
    assert response.status_code == 400


def test_valid_restore_request(client, monkeypatch):
    json_request = make_transfer_request()
    json_request["now"] = 1700000000.0
    monkeypatch.setattr(gcp_firestore, 'get_transfer', Mock(return_value=json_request))

    response = client.post('/transfer_restore', json={
        "code": json_request["code"],
    })

    assert response.is_json
    assert list(response.json['transfer']) == [
        "now",
        "code",
        "current",
        "favourite",
        "previous",
        "settings",
    ]
    assert response.json['transfer']["now"] == json_request["now"]
    assert response.json['transfer']["code"] == json_request["code"]
    assert response.json['transfer']["settings"] == json_request["settings"]
    assert response.json['transfer']["current"] == json_request["current"]
    assert response.json['transfer']["previous"] == json_request["previous"]
    assert response.json['transfer']["favourite"] == json_request["favourite"]
    assert response.status_code == 200


def test_valid_request_but_unknown_code(client, monkeypatch):
    monkeypatch.setattr(gcp_firestore, 'get_transfer', Mock(return_value=None))

    response = client.post('/transfer_restore', json={'code': '6000000061'})

    assert response.is_json
    assert response.json['transfer'] == {}
    assert response.json['error'] == RequestValidationTransfer.RESPONSE_ERROR_JSON_NOT_VALID
    assert response.json['reason'] == RequestValidationTransfer.RESPONSE_REASON_NO_JSON_FOR_CODE
    assert response.status_code == 400


def test_json_not_sent_restore_request(client):
    response = client.post('/transfer_restore')

    assert response.json['transfer'] == {}
    assert response.json['error'] == RequestValidationTransfer.RESPONSE_ERROR_JSON_NOT_VALID
    assert response.json['reason'] == RequestValidationTransfer.RESPONSE_REASON_NO_JSON
    assert response.status_code == 400
