import hashlib
from typing import ClassVar

from flask import jsonify
from jsonschema import ValidationError, validate


class RequestValidation:
    _JSONSCHEMA_REQUEST_RETRIEVE: ClassVar[dict] = {
        "type": "object",
        "properties": {
            "code": {
                "type": "string",
                "minLength": 10,
                "maxLength": 10
            },
        },
        "required": ["code"]
    }

    RESPONSE_ERROR_JSON_NOT_VALID = 'JSON not valid'
    RESPONSE_ERROR_UNABLE_TO_COMPLETE_SEND = 'unable to complete send'
    RESPONSE_REASON_CRC_FAIL = 'CRC fail'
    RESPONSE_REASON_EMPTY_JSON = 'empty JSON'
    RESPONSE_REASON_LENGTH_CODE = "'' is too short"
    RESPONSE_REASON_NO_CODE = 'no code'
    RESPONSE_REASON_NO_JSON = 'no JSON'
    RESPONSE_REASON_NO_JSON_FOR_CODE = 'no JSON for code'

    def check_code(self, payload):
        if payload == {}:
            return self.RESPONSE_REASON_EMPTY_JSON

        code = payload.get('code')
        if code is None:
            return self.RESPONSE_REASON_NO_CODE

        if not isinstance(code, str) or len(code) != 10:
            return self.RESPONSE_REASON_LENGTH_CODE

        if not self._crc_check(code):
            return self.RESPONSE_REASON_CRC_FAIL

        return None

    @staticmethod
    def _crc_check(code):
        return code[8:] == hashlib.md5(code[:8].encode('utf-8')).hexdigest()[:2]

    @staticmethod
    def check_against_jsonschema(json, schema):
        validate(instance=json, schema=schema)

    def check_request_receive(self, request):
        payload = request.get_json(silent=True)
        if payload is None:
            return self.RESPONSE_REASON_NO_JSON

        try:
            self.check_against_jsonschema(payload, self._JSONSCHEMA_REQUEST_RETRIEVE)
        except ValidationError as e:
            return e.message

        if not self._crc_check(payload.get('code')):
            return self.RESPONSE_REASON_CRC_FAIL

        return None

    def report_error_with_request(self, reason):
        return jsonify({'error': self.RESPONSE_ERROR_JSON_NOT_VALID, 'reason': reason}), 400
