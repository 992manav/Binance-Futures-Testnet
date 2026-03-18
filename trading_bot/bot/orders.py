"""Order request/response orchestration."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

from .client import BinanceFuturesTestnetClient


@dataclass(frozen=True)
class OrderRequest:
    symbol: str
    side: str
    order_type: str
    quantity: Decimal
    price: Decimal | None = None


def _safe_decimal(value: Any) -> Decimal | None:
    if value in (None, ""):
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


def _extract_avg_price(order_data: dict[str, Any]) -> str | None:
    avg_price = _safe_decimal(order_data.get("avgPrice"))
    if avg_price is not None and avg_price > 0:
        return format(avg_price, "f")

    executed_qty = _safe_decimal(order_data.get("executedQty"))
    cum_quote = _safe_decimal(order_data.get("cumQuote"))
    if executed_qty and executed_qty > 0 and cum_quote and cum_quote > 0:
        return format((cum_quote / executed_qty), "f")

    return None


def place_order(
    client: BinanceFuturesTestnetClient,
    request: OrderRequest,
) -> dict[str, Any]:
    """Place an order and return normalized output for display."""
    response = client.place_order(
        symbol=request.symbol,
        side=request.side,
        order_type=request.order_type,
        quantity=request.quantity,
        price=request.price,
    )

    result = {
        "symbol": response.get("symbol", request.symbol),
        "side": response.get("side", request.side),
        "type": response.get("type", request.order_type),
        "orderId": response.get("orderId"),
        "status": response.get("status"),
        "executedQty": str(response.get("executedQty", "0")),
        "avgPrice": _extract_avg_price(response),
        "raw": response,
    }
    return result
