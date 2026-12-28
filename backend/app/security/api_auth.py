import hashlib
import hmac
import os

from fastapi import Header, HTTPException


API_KEY = os.getenv(
    "JARVIS_API_KEY",
    "jarvis-development-key"
)


API_KEY_HASH = hashlib.sha256(
    API_KEY.encode("utf-8")
).hexdigest()


def authenticate_request(
    x_api_key: str | None = Header(
        default=None,
        alias="X-API-Key"
    )
):
    """
    Authenticate an HTTP request using the JARVIS API key.

    The requester identity is determined by the server.
    Client-provided requester identity headers are not trusted.
    """

    if not isinstance(x_api_key, str):
        raise HTTPException(
            status_code=401,
            detail="Authentication required."
        )

    if not x_api_key.strip():
        raise HTTPException(
            status_code=401,
            detail="Authentication required."
        )

    supplied_hash = hashlib.sha256(
        x_api_key.encode("utf-8")
    ).hexdigest()

    if not hmac.compare_digest(
        supplied_hash,
        API_KEY_HASH
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication credentials."
        )

    return "api_user"