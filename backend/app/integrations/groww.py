import hashlib
import hmac
import json
import time
from collections.abc import AsyncIterator
from datetime import date, datetime
from typing import Any

import httpx

from app.config import Settings


class GrowwAPIError(RuntimeError):
    pass


class LiveTradingDisabled(RuntimeError):
    pass


class GrowwClient:
    """Groww boundary.

    Endpoint paths and authentication headers are intentionally centralized because broker APIs
    change. Validate these defaults against the current Groww Trade API account documentation.
    """

    PATHS = {
        "holdings": "/v1/holdings",
        "positions": "/v1/positions",
        "orders": "/v1/orders",
        "funds": "/v1/funds",
        "transactions": "/v1/transactions",
        "quote": "/v1/market/quote",
        "historical": "/v1/market/historical",
    }

    def __init__(self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None):
        self.settings = settings
        self.client = httpx.AsyncClient(
            base_url=settings.groww_api_base_url.rstrip("/"),
            timeout=httpx.Timeout(30, connect=10),
            transport=transport,
        )

    async def __aenter__(self) -> "GrowwClient":
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.client.aclose()

    def _headers(self, payload: str = "") -> dict[str, str]:
        token = self.settings.groww_access_token.get_secret_value()
        headers = {"Accept": "application/json", "User-Agent": "AlphaForge/0.1"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
            return headers
        key = self.settings.groww_api_key.get_secret_value()
        secret = self.settings.groww_api_secret.get_secret_value()
        timestamp = str(int(time.time() * 1000))
        signature = hmac.new(
            secret.encode(), f"{timestamp}{payload}".encode(), hashlib.sha256
        ).hexdigest()
        headers.update({"X-API-KEY": key, "X-TIMESTAMP": timestamp, "X-SIGNATURE": signature})
        return headers

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        body: dict[str, Any] | None = None,
    ) -> Any:
        payload = json.dumps(body, separators=(",", ":"), sort_keys=True) if body else ""
        response = await self.client.request(
            method,
            path,
            params=params,
            content=payload or None,
            headers={**self._headers(payload), "Content-Type": "application/json"},
        )
        if response.status_code >= 400:
            raise GrowwAPIError(
                f"Groww {method} {path} failed ({response.status_code}): {response.text[:500]}"
            )
        data = response.json()
        return data.get("data", data) if isinstance(data, dict) else data

    async def holdings(self) -> list[dict[str, Any]]:
        return list(await self._request("GET", self.PATHS["holdings"]))

    async def positions(self) -> list[dict[str, Any]]:
        return list(await self._request("GET", self.PATHS["positions"]))

    async def orders(self) -> list[dict[str, Any]]:
        return list(await self._request("GET", self.PATHS["orders"]))

    async def funds(self) -> dict[str, Any]:
        return dict(await self._request("GET", self.PATHS["funds"]))

    async def transactions(self, start: date, end: date) -> list[dict[str, Any]]:
        return list(
            await self._request(
                "GET",
                self.PATHS["transactions"],
                params={"start_date": start.isoformat(), "end_date": end.isoformat()},
            )
        )

    async def quote(self, exchange: str, symbol: str) -> dict[str, Any]:
        return dict(
            await self._request(
                "GET", self.PATHS["quote"], params={"exchange": exchange, "symbol": symbol}
            )
        )

    async def historical(
        self, exchange: str, symbol: str, start: datetime, end: datetime, interval: str = "1d"
    ) -> AsyncIterator[dict[str, Any]]:
        cursor: str | None = None
        while True:
            params = {
                "exchange": exchange,
                "symbol": symbol,
                "start": start.isoformat(),
                "end": end.isoformat(),
                "interval": interval,
            }
            if cursor:
                params["cursor"] = cursor
            page = await self._request("GET", self.PATHS["historical"], params=params)
            rows = page.get("items", page) if isinstance(page, dict) else page
            for row in rows:
                yield row
            cursor = page.get("next_cursor") if isinstance(page, dict) else None
            if not cursor:
                break

    async def place_order(self, order: dict[str, Any]) -> dict[str, Any]:
        if not self.settings.groww_enable_live_trading:
            raise LiveTradingDisabled("Set GROWW_ENABLE_LIVE_TRADING=true after independent review")
        idempotency_key = hashlib.sha256(json.dumps(order, sort_keys=True).encode()).hexdigest()
        return dict(
            await self._request(
                "POST", self.PATHS["orders"], body={**order, "idempotency_key": idempotency_key}
            )
        )
