"""Shared and security-conscious API response helpers."""

from collections.abc import Mapping
from typing import Any

from flask import Response, jsonify


# The login endpoint may explicitly return access_token after successful
# credential verification. Other token fields remain prohibited.
_ALWAYS_FORBIDDEN_KEYS = {
    "password",
    "passwordhash",
    "hashedpassword",
    "passwd",
    "pwd",
    "secret",
    "jwt",
}

_TOKEN_KEY = "accesstoken"


def _normalize_key(key: Any) -> str:
    """Normalize a payload key for sensitive-field detection."""

    return "".join(
        character
        for character in str(key).lower()
        if character.isalnum()
    )


def _validate_public_payload(
    value: Any,
    *,
    allow_access_token: bool,
    path: str = "data",
) -> None:
    """Reject sensitive fields before including payload data in a response."""

    if isinstance(value, Mapping):
        for key, nested_value in value.items():
            normalized_key = _normalize_key(key)
            current_path = f"{path}.{key}"

            is_password_or_secret = (
                normalized_key in _ALWAYS_FORBIDDEN_KEYS
                or "password" in normalized_key
                or "secret" in normalized_key
                or normalized_key == "jwt"
            )

            is_token = "token" in normalized_key

            if is_password_or_secret:
                raise ValueError(
                    f"Sensitive field cannot be returned: {current_path}"
                )

            if is_token:
                explicitly_allowed = (
                    normalized_key == _TOKEN_KEY
                    and allow_access_token
                )

                if not explicitly_allowed:
                    raise ValueError(
                        f"Token field cannot be returned by default: "
                        f"{current_path}"
                    )

            _validate_public_payload(
                nested_value,
                allow_access_token=allow_access_token,
                path=current_path,
            )

    elif isinstance(value, (list, tuple)):
        for index, item in enumerate(value):
            _validate_public_payload(
                item,
                allow_access_token=allow_access_token,
                path=f"{path}[{index}]",
            )


def success_response(
    data: Any,
    status_code: int = 200,
    *,
    allow_access_token: bool = False,
) -> tuple[Response, int]:
    """Return a successful response using the required data envelope.

    Supported status codes:
    - 200: successful GET, PATCH, or DELETE
    - 201: successful resource creation

    allow_access_token must only be enabled for a successful login response
    after the supplied credentials have been verified.
    """

    if type(status_code) is not int or status_code not in {200, 201}:
        raise ValueError(
            "Success status_code must be either 200 or 201."
        )

    if type(allow_access_token) is not bool:
        raise TypeError("allow_access_token must be a boolean.")

    _validate_public_payload(
        data,
        allow_access_token=allow_access_token,
    )

    response = jsonify({"data": data})
    response.status_code = status_code
    return response, status_code


def error_response(
    message: str,
    status_code: int = 400,
) -> tuple[Response, int]:
    """Return a safe, human-readable API error envelope.

    Do not pass raw exception strings, database errors, credentials,
    password values, or token values as the error message.
    """

    if type(status_code) is not int or not 400 <= status_code <= 599:
        raise ValueError(
            "Error status_code must be between 400 and 599."
        )

    if not isinstance(message, str) or not message.strip():
        raise ValueError("Error message must be a non-empty string.")

    response = jsonify({"error": message.strip()})
    response.status_code = status_code
    return response, status_code