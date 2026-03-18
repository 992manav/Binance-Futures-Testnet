"""Validation helpers for CLI inputs."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

from .exceptions import ValidationError

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT"}
SYMBOL_PATTERN = re.compile(r"^[A-Z0-9]{3,20}$")


def validate_symbol(value: str) -> str:
    symbol = value.strip().upper()
    if not symbol:
        raise ValidationError("Symbol is required.")
    if not SYMBOL_PATTERN.match(symbol):
        raise ValidationError(
            "Symbol must be 3-20 characters and contain only letters/numbers."
        )
    return symbol


def validate_side(value: str) -> str:
    side = value.strip().upper()
    if side not in VALID_SIDES:
        raise ValidationError(f"Side must be one of: {', '.join(sorted(VALID_SIDES))}.")
    return side


def validate_order_type(value: str) -> str:
    order_type = value.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Order type must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return order_type


def validate_positive_decimal(name: str, value: str) -> Decimal:
    try:
        parsed = Decimal(value)
    except (InvalidOperation, TypeError) as exc:
        raise ValidationError(f"{name} must be a valid number.") from exc

    if parsed <= 0:
        raise ValidationError(f"{name} must be greater than 0.")

    return parsed


def validate_price_for_order(order_type: str, price: str | None) -> Decimal | None:
    if order_type == "LIMIT":
        if price is None:
            raise ValidationError("Price is required for LIMIT orders.")
        return validate_positive_decimal("Price", price)

    if price is not None:
        raise ValidationError("Price must only be provided for LIMIT orders.")

    return None
