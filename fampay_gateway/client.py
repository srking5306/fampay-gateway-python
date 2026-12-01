"""Zero-dependency HTTP client for SR King FamPay Gateway public API."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Optional

DEFAULT_BASE_URL = "https://fampaygateway.lovable.app"


@dataclass(frozen=True)
class OrderStatus:
    ok: bool
    order_id: str
    status: str
    paid: bool
    amount: float
    pay_url: str
    check_url: str
    txn_id: Optional[str] = None
    tag: Optional[str] = None
    utr: Optional[str] = None
    verified_at: Optional[str] = None
    raw: dict[str, Any] = None  # type: ignore[assignment]


class FamPayGateway:
    """Client for creating locked UPI payment links and verifying payments."""

    def __init__(self, code: str, base_url: str = DEFAULT_BASE_URL, timeout: float = 15.0) -> None:
        clean = (code or "").strip().upper()
        if not clean:
            raise ValueError("Gateway code is required (find it on your SR King dashboard).")
        self.code = clean
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def create_link(self, amount: float, order_id: str, redirect_url: str = "") -> str:
        """Build a locked 31-day UPI payment link locally with zero network calls."""
        if amount <= 0 or amount > 100000:
            raise ValueError("amount must be between 0.01 and 100000 INR.")
        oid = urllib.parse.quote(order_id.strip(), safe=".-_")
        url = f"{self.base_url}/pay/{self.code}/{amount}?order_id={oid}"
        if redirect_url.strip():
            safe_redirect = redirect_url.strip().replace("#", "%23").replace(" ", "%20")
            url += f"&redirect_url={safe_redirect}"
        return url

    def _get_json(self, path: str, params: dict[str, str]) -> dict[str, Any]:
        qs = urllib.parse.urlencode(params)
        req = urllib.request.Request(
            f"{self.base_url}{path}?{qs}",
            headers={"Accept": "application/json", "User-Agent": "fampay-gateway-python/1.0.0"},
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            try:
                return json.loads(body)
            except json.JSONDecodeError:
                return {"ok": False, "status": "http_error", "message": f"HTTP {exc.code}: {body[:160]}"}

    def get_order(self, order_id: str) -> OrderStatus:
        """Fetch current status of an order (also triggers server-side verification)."""
        data = self._get_json("/api/public/order", {"code": self.code, "order_id": order_id.strip()})
        return OrderStatus(
            ok=bool(data.get("ok")),
            order_id=str(data.get("order_id") or order_id),
            status=str(data.get("status") or "unknown"),
            paid=data.get("paid") is True,
            amount=float(data.get("amount") or 0),
            pay_url=str(data.get("pay_url") or ""),
            check_url=str(data.get("check_url") or ""),
            txn_id=data.get("txn_id"),
            tag=data.get("tag"),
            utr=data.get("utr"),
            verified_at=data.get("verified_at"),
            raw=data,
        )

    def is_paid(self, order_id: str, expected_amount: float, tolerance: float = 0.50) -> bool:
        """Return True only when the order is verified and paid amount matches within paise-offset tolerance."""
        status = self.get_order(order_id)
        return status.paid and expected_amount <= status.amount <= expected_amount + tolerance

    def wait_until_paid(
        self,
        order_id: str,
        expected_amount: float,
        timeout_seconds: int = 300,
        poll_interval: float = 5.0,
    ) -> Optional[OrderStatus]:
        """Poll until verified or timeout expires. Run in a background thread/task for bots."""
        deadline = time.time() + timeout_seconds
        while time.time() < deadline:
            status = self.get_order(order_id)
            if status.paid and expected_amount <= status.amount <= expected_amount + 0.50:
                return status
            if status.status == "expired":
                return None
            time.sleep(poll_interval)
        return None
