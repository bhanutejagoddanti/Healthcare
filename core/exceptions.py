"""Consistent JSON error responses for the whole API.

Every error is returned as:
    {"success": false, "status_code": 400, "message": "...", "errors": {...}}
"""
import logging

from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError as DjangoValidationError
from django.db import IntegrityError
from django.http import Http404
from rest_framework import exceptions, status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


def _first(value):
    while isinstance(value, (list, tuple)) and value:
        value = value[0]
    return str(value)


def _message_from(detail):
    if isinstance(detail, dict):
        for key in ("detail", "non_field_errors"):
            if key in detail and len(detail) == 1:
                return _first(detail[key])
        return "Validation failed."
    return _first(detail)


def custom_exception_handler(exc, context):
    if isinstance(exc, DjangoValidationError):
        exc = exceptions.ValidationError(
            exc.message_dict if hasattr(exc, "message_dict") else exc.messages
        )
    elif isinstance(exc, IntegrityError):
        exc = exceptions.ValidationError("This record conflicts with an existing record.")

    response = exception_handler(exc, context)

    if response is None:
        # Unhandled server error: log it, never leak internals in production.
        logger.exception("Unhandled API error", exc_info=exc)
        if settings.DEBUG:
            return None  # let Django show the debug page
        return Response(
            {
                "success": False,
                "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
                "message": "An unexpected error occurred.",
                "errors": {},
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    detail = response.data
    errors = detail if isinstance(detail, dict) else {"non_field_errors": detail}
    if isinstance(errors, dict) and set(errors) == {"detail"}:
        errors = {}
    response.data = {
        "success": False,
        "status_code": response.status_code,
        "message": _message_from(detail),
        "errors": errors,
    }
    return response
