from decimal import Decimal

from bot.orders import OrderRequest, _extract_avg_price, place_order


class DummyClient:
    def __init__(self, response: dict):
        self.response = response

    def place_order(self, **kwargs):
        self.called_with = kwargs
        return self.response


def test_extract_avg_price_prefers_avgprice_field() -> None:
    payload = {"avgPrice": "74016.5", "executedQty": "0.002", "cumQuote": "148.03"}
    assert _extract_avg_price(payload) == "74016.5"


def test_extract_avg_price_computes_from_quote_and_qty() -> None:
    payload = {"avgPrice": "0", "executedQty": "2", "cumQuote": "10"}
    assert _extract_avg_price(payload) == "5"


def test_place_order_returns_normalized_response() -> None:
    request = OrderRequest(
        symbol="BTCUSDT",
        side="BUY",
        order_type="MARKET",
        quantity=Decimal("0.002"),
    )
    client = DummyClient(
        {
            "symbol": "BTCUSDT",
            "side": "BUY",
            "type": "MARKET",
            "orderId": 123,
            "status": "FILLED",
            "executedQty": "0.002",
            "avgPrice": "74016.0",
        }
    )

    result = place_order(client, request)

    assert client.called_with["symbol"] == "BTCUSDT"
    assert result["orderId"] == 123
    assert result["status"] == "FILLED"
    assert result["executedQty"] == "0.002"
    assert result["avgPrice"] == "74016.0"
