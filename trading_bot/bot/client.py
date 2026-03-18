"""Binance Futures Testnet API client wrapper."""

from __future__ import annotations

import hashlib
import hmac
import logging
import time
from decimal import Decimal
from typing import Any
from urllib.parse import urlencode

import httpx

from .exceptions import ApiError, NetworkError


class BinanceFuturesTestnetClient:
    """Client for Binance USDT-M Futures testnet signed endpoints."""

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = "https://testnet.binancefuture.com",
        timeout_seconds: float = 10.0,
        recv_window: int = 5000,
    ) -> None:
        self._api_key = api_key
        self._api_secret = api_secret.encode("utf-8")
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout_seconds
        self._recv_window = recv_window
        self._logger = logging.getLogger("bot.client")

    def _signed_request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        params = params.copy() if params else {}
        params["timestamp"] = int(time.time() * 1000)
        params["recvWindow"] = self._recv_window

        query_string = urlencode(params, doseq=True)
        signature = hmac.new(
            self._api_secret,
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        signed_params = {**params, "signature": signature}

        url = f"{self._base_url}{path}"
        headers = {"X-MBX-APIKEY": self._api_key}
        safe_params = {k: v for k, v in params.items() if k != "signature"}

        self._logger.info("API Request | %s %s | params=%s", method, path, safe_params)

        try:
            with httpx.Client(timeout=self._timeout) as client:
                response = client.request(
                    method=method,
                    url=url,
                    headers=headers,
                    params=signed_params,
                )
        except httpx.RequestError as exc:
            self._logger.exception("Network error during API call")
            raise NetworkError(f"Network error while calling Binance API: {exc}") from exc

        if response.status_code >= 400:
            self._logger.error(
                "API Error | status=%s | body=%s",
                response.status_code,
                response.text,
            )
            raise ApiError(
                f"Binance API returned {response.status_code}: {response.text}"
            )

        data = response.json()
        self._logger.info("API Response | %s %s | body=%s", method, path, data)
        return data

    @staticmethod
    def _to_str(value: Decimal) -> str:
        return format(value.normalize(), "f")

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: Decimal,
        price: Decimal | None = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": self._to_str(quantity),
        }

        if order_type == "LIMIT":
            if price is None:
                raise ValueError("Price is required for LIMIT orders")
            params["price"] = self._to_str(price)
            params["timeInForce"] = "GTC"

        order_response = self._signed_request("POST", "/fapi/v1/order", params)

        order_id = order_response.get("orderId")
        if order_id:
            details = self.get_order(symbol=symbol, order_id=int(order_id))
            merged = {**order_response, **details}
            return merged

        return order_response

    def get_order(self, symbol: str, order_id: int) -> dict[str, Any]:
        params = {
            "symbol": symbol,
            "orderId": order_id,
        }
        return self._signed_request("GET", "/fapi/v1/order", params)
