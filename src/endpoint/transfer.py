import json

from flask import Response, jsonify

from cloud.gcp import gcp_firestore
from cloud.gcp.unable_to_send_exception import UnableToSendException
from validation.request_validation_transfer import RequestValidationTransfer

TRANSFER_RESPONSE_KEY_ORDER = (
    'now',
    'code',
    'current',
    'favourite',
    'previous',
    'settings',
)


def transfer_backup(request):
    request_validation = RequestValidationTransfer()
    invalid_reason = request_validation.check_request_transfer_backup(request)
    if invalid_reason is not None:
        return request_validation.report_error_with_request(invalid_reason)

    payload = request.get_json(silent=True)
    try:
        gcp_firestore.save_transfer(payload['code'], payload)
        return Response(status=200)
    except UnableToSendException as e:
        return request_validation.report_error_with_request(e.message)


def transfer_restore(request):
    request_validation = RequestValidationTransfer()
    invalid_reason = request_validation.check_request_receive(request)
    if invalid_reason is not None:
        return _transfer_error_response(invalid_reason)

    code = request.get_json(silent=True)['code']
    transfer = gcp_firestore.get_transfer(code)
    if transfer is not None:
        return _transfer_success_response(transfer)

    return _transfer_error_response(
        RequestValidationTransfer.RESPONSE_REASON_NO_JSON_FOR_CODE)


def _transfer_success_response(transfer):
    body = {
        'error': '',
        'reason': '',
        'transfer': _ordered_transfer(transfer),
    }
    return Response(
        json.dumps(body, separators=(',', ':')) + '\n',
        status=200,
        mimetype='application/json',
    )


def _ordered_transfer(transfer):
    ordered = {}
    for key in TRANSFER_RESPONSE_KEY_ORDER:
        if key in transfer:
            ordered[key] = _sort_nested(transfer[key])
    extra_keys = sorted(set(transfer) - set(TRANSFER_RESPONSE_KEY_ORDER))
    for key in extra_keys:
        ordered[key] = _sort_nested(transfer[key])
    return ordered


def _sort_nested(value):
    if isinstance(value, dict):
        return {key: _sort_nested(value[key]) for key in sorted(value)}
    if isinstance(value, list):
        return [_sort_nested(item) for item in value]
    return value


def _transfer_error_response(reason):
    return jsonify(
        {
            'transfer': {},
            'error': RequestValidationTransfer.RESPONSE_ERROR_JSON_NOT_VALID,
            'reason': reason
        }
    ), 400
