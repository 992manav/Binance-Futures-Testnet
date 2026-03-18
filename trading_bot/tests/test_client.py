from decimal import Decimal

import httpx
import pytest

from bot.client import BinanceFuturesTestnetClient
from bot.exceptions import ApiError, NetworkError


class MockResponse:
    def __init__(self, status_code: int, json_data: dict | None = None, text: str = ""):
        self.status_code = status_code
        self._json_data = json_data or {}
        self.text = text

    def json(self):
        return self._json_data


class MockHttpClient:
    def __init__(self, response=None, raises: Exception | None = None):
        self._response = response
        self._raises = raises
        self.captured = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def request(self, method, url, headers=None, params=None):
        self.captured = {
            "method": method,
            "url": url,
            "headers": headers,
            "params": params,
        }
        if self._raises:
            raise self._raises
        return self._response


def test_signed_request_success(monkeypatch) -> None:
    holder = {}

    def fake_client(*args, **kwargs):
        client = MockHttpClient(response=MockResponse(200, {"ok": True}))
        holder["client"] = client
        return client

    monkeypatch.setattr(httpx, "Client", fake_client)

    client = BinanceFuturesTestnetClient(api_key="k", api_secret="s")
    data = client._signed_request("GET", "/fapi/v1/order", {"symbol": "BTCUSDT"})

    assert data == {"ok": True}
    req = holder["client"].captured
    assert req["headers"]["X-MBX-APIKEY"] == "k"
    assert req["params"]["symbol"] == "BTCUSDT"
    assert "signature" in req["params"]
    assert "timestamp" in req["params"]


def test_signed_request_raises_api_error(monkeypatch) -> None:
    def fake_client(*args, **kwargs):
        return MockHttpClient(response=MockResponse(400, text='{"code":-1}'))

    monkeypatch.setattr(httpx, "Client", fake_client)

    client = BinanceFuturesTestnetClient(api_key="k", api_secret="s")
    with pytest.raises(ApiError):
        client._signed_request("POST", "/fapi/v1/order", {"symbol": "BTCUSDT"})


def test_signed_request_raises_network_error(monkeypatch) -> None:
    request = httpx.Request("GET", "https://testnet.binancefuture.com")

    def fake_client(*args, **kwargs):
        return MockHttpClient(raises=httpx.RequestError("boom", request=request))

    monkeypatch.setattr(httpx, "Client", fake_client)

    client = BinanceFuturesTestnetClient(api_key="k", api_secret="s")
    with pytest.raises(NetworkError):
        client._signed_request("GET", "/fapi/v1/order", {"symbol": "BTCUSDT"})


def test_place_order_limit_adds_timeinforce(monkeypatch) -> None:
    client = BinanceFuturesTestnetClient(api_key="k", api_secret="s")

    calls = []

    def fake_signed_request(method, path, params):
        calls.append((method, path, params))
        if path == "/fapi/v1/order" and method == "POST":
            return {"orderId": 999, "symbol": "BTCUSDT"}
        return {"orderId": 999, "status": "NEW"}

    monkeypatch.setattr(client, "_signed_request", fake_signed_request)

    response = client.place_order(
        symbol="BTCUSDT",
        side="SELL",
        order_type="LIMIT",
        quantity=Decimal("0.001"),
        price=Decimal("120000"),
    )

    assert response["orderId"] == 999
    assert calls[0][2]["timeInForce"] == "GTC"
