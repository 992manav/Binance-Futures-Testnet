from __future__ import annotations

import argparse
from decimal import Decimal

import pytest

import cli
from bot.exceptions import ApiError, ConfigurationError, NetworkError, ValidationError


def test_parse_request_success() -> None:
    args = argparse.Namespace(
        symbol="BTCUSDT",
        side="BUY",
        order_type="MARKET",
        quantity="0.002",
        price=None,
    )

    req = cli.parse_request(args)

    assert req.symbol == "BTCUSDT"
    assert req.side == "BUY"
    assert req.order_type == "MARKET"
    assert req.quantity == Decimal("0.002")


def test_parse_request_invalid_raises_validation_error() -> None:
    args = argparse.Namespace(
        symbol="BT#",
        side="BUY",
        order_type="MARKET",
        quantity="0.002",
        price=None,
    )

    try:
        cli.parse_request(args)
        assert False, "Expected validation error"
    except ValidationError:
        assert True


def test_ensure_credentials_missing_raises() -> None:
    with pytest.raises(ConfigurationError) as exc:
        cli.ensure_credentials("", "")
    assert "Missing API credentials" in str(exc.value)


def test_main_returns_api_error_code(monkeypatch) -> None:
    monkeypatch.setattr(
        cli.sys,
        "argv",
        [
            "cli.py",
            "--symbol",
            "BTCUSDT",
            "--side",
            "BUY",
            "--type",
            "MARKET",
            "--quantity",
            "0.002",
            "--api-key",
            "k",
            "--api-secret",
            "s",
            "--log-file",
            "logs/test_cli_api.log",
        ],
    )

    def fake_place_order(*args, **kwargs):
        raise ApiError("boom")

    monkeypatch.setattr(cli, "place_order", fake_place_order)

    assert cli.main() == 3


def test_main_returns_network_error_code(monkeypatch) -> None:
    monkeypatch.setattr(
        cli.sys,
        "argv",
        [
            "cli.py",
            "--symbol",
            "BTCUSDT",
            "--side",
            "BUY",
            "--type",
            "MARKET",
            "--quantity",
            "0.002",
            "--api-key",
            "k",
            "--api-secret",
            "s",
            "--log-file",
            "logs/test_cli_network.log",
        ],
    )

    def fake_place_order(*args, **kwargs):
        raise NetworkError("boom")

    monkeypatch.setattr(cli, "place_order", fake_place_order)

    assert cli.main() == 4
