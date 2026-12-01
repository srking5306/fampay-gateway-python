"""HMAC-SHA256 webhook signature verification for SR King FamPay Gateway."""

from __future__ import annotations

import hashlib
import hmac
from typing import Union


def verify_webhook_signature(
    raw_body: Union[bytes, str],
    timestamp: str,
    signature: str,
    secret: str,
) -> bool:
    """Verify the X-SRKing-Signature header using constant-time comparison."""
    if not raw_body or not timestamp or not signature or not secret:
        return False
    body_bytes = raw_body.encode("utf-8") if isinstance(raw_body, str) else raw_body
    payload = f"{timestamp}.".encode("utf-8") + body_bytes
    expected = "sha256=" + hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(signature.strip(), expected)
