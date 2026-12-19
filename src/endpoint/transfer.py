from flask import Response, jsonify

from cloud.gcp import gcp_firestore
from cloud.gcp.unable_to_send_exception import UnableToSendException
from validation.request_validation_transfer import RequestValidationTransfer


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
        return jsonify(
            {
                'transfer': transfer,
                'error': "",
                'reason': ""
            }
        ), 200

    return _transfer_error_response(
        RequestValidationTransfer.RESPONSE_REASON_NO_JSON_FOR_CODE)


def _transfer_error_response(reason):
    return jsonify(
        {
            'transfer': {},
            'error': RequestValidationTransfer.RESPONSE_ERROR_JSON_NOT_VALID,
            'reason': reason
        }
    ), 400
