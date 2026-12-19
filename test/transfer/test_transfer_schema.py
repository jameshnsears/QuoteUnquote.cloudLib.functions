import pytest
from jsonschema import ValidationError

from transfer.payloads import make_transfer_request
from validation.request_validation_transfer import RequestValidationTransfer


def test_valid_transfer_schema_with_new_appearance_elements():
    json_in_request = make_transfer_request(
        code="qski!$£90d",
        appearance_extras={
            "APPEARANCE_AUTHOR_TEXT_SIZE": 0,
            "APPEARANCE_AUTHOR_TEXT_COLOUR": "",
            "APPEARANCE_AUTHOR_TEXT_HIDE": False,
            "APPEARANCE_POSITION_TEXT_SIZE": 0,
            "APPEARANCE_POSITION_TEXT_COLOUR": "",
            "APPEARANCE_POSITION_TEXT_HIDE": False,
            "APPEARANCE_REMOVE_SPACE_ABOVE_TOOLBAR": False,
        })

    request_validation_transfer = RequestValidationTransfer()

    assert request_validation_transfer.check_against_jsonschema(
        json_in_request,
        RequestValidationTransfer.JSONSCHEMA_REQUEST_TRANSFER_BACKUP) is None


def test_valid_transfer_schema():
    json_in_request = make_transfer_request(code="qski!$£90d")

    request_validation_transfer = RequestValidationTransfer()

    assert request_validation_transfer.check_against_jsonschema(
        json_in_request,
        RequestValidationTransfer.JSONSCHEMA_REQUEST_TRANSFER_BACKUP) is None


def test_invalid_transfer_schema():
    json_in_request = make_transfer_request()
    del json_in_request["code"]

    request_validation_transfer = RequestValidationTransfer()

    with pytest.raises(ValidationError) as validation_error_exception:
        request_validation_transfer.check_against_jsonschema(
            json_in_request,
            RequestValidationTransfer.JSONSCHEMA_REQUEST_TRANSFER_BACKUP)

    assert validation_error_exception.value.message == "'code' is a required property"
