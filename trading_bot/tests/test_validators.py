from decimal import Decimal

import pytest

from bot.exceptions import ValidationError
from bot.validators import (
    validate_order_type,
    validate_positive_decimal,
    validate_price_for_order,
    validate_side,
    validate_symbol,
)


def test_validate_symbol_normalizes_input() -> None:
    assert validate_symbol(" btcusdt ") == "BTCUSDT"


@pytest.mark.parametrize("bad_symbol", ["", "  ", "bt#usdt", "ab", "x" * 21])
def test_validate_symbol_rejects_invalid_values(bad_symbol: str) -> None:
    with pytest.raises(ValidationError):
        validate_symbol(bad_symbol)


@pytest.mark.parametrize("value,expected", [("buy", "BUY"), ("SELL", "SELL")])
def test_validate_side_accepts_supported_values(value: str, expected: str) -> None:
    assert validate_side(value) == expected


def test_validate_side_rejects_invalid_value() -> None:
    with pytest.raises(ValidationError):
        validate_side("HOLD")


@pytest.mark.parametrize("value,expected", [("market", "MARKET"), ("LIMIT", "LIMIT")])
def test_validate_order_type_accepts_supported_values(value: str, expected: str) -> None:
    assert validate_order_type(value) == expected


def test_validate_order_type_rejects_invalid_value() -> None:
    with pytest.raises(ValidationError):
        validate_order_type("STOP")


@pytest.mark.parametrize("value", ["0", "-1", "abc"])
def test_validate_positive_decimal_rejects_invalid_value(value: str) -> None:
    with pytest.raises(ValidationError):
        validate_positive_decimal("Quantity", value)


def test_validate_positive_decimal_accepts_valid_number() -> None:
    assert validate_positive_decimal("Quantity", "1.25") == Decimal("1.25")


def test_validate_price_for_limit_requires_price() -> None:
    with pytest.raises(ValidationError):
        validate_price_for_order("LIMIT", None)


def test_validate_price_for_market_rejects_price() -> None:
    with pytest.raises(ValidationError):
        validate_price_for_order("MARKET", "100")


def test_validate_price_for_limit_accepts_valid_price() -> None:
    assert validate_price_for_order("LIMIT", "120000") == Decimal("120000")
