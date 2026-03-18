"""CLI entry point for placing Binance Futures Testnet orders."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path
from typing import Callable

from dotenv import load_dotenv

from bot.client import BinanceFuturesTestnetClient
from bot.exceptions import ApiError, ConfigurationError, NetworkError, ValidationError
from bot.logging_config import configure_logging
from bot.orders import OrderRequest, place_order
from bot.validators import (
    VALID_ORDER_TYPES,
    VALID_SIDES,
    validate_order_type,
    validate_positive_decimal,
    validate_price_for_order,
    validate_side,
    validate_symbol,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Place MARKET/LIMIT orders on Binance Futures Testnet (USDT-M)."
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Launch guided interactive prompts (menu-based UX)",
    )
    parser.add_argument("--symbol", help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", help="BUY or SELL")
    parser.add_argument("--type", dest="order_type", help="MARKET or LIMIT")
    parser.add_argument("--quantity", help="Order quantity")
    parser.add_argument("--price", help="Order price (required for LIMIT)")
    parser.add_argument(
        "--api-key",
        default=os.getenv("BINANCE_API_KEY"),
        help="Binance API key (or BINANCE_API_KEY env var)",
    )
    parser.add_argument(
        "--api-secret",
        default=os.getenv("BINANCE_API_SECRET"),
        help="Binance API secret (or BINANCE_API_SECRET env var)",
    )
    parser.add_argument(
        "--base-url",
        default="https://testnet.binancefuture.com",
        help="Binance Futures Testnet base URL",
    )
    parser.add_argument(
        "--log-file",
        default="logs/trading_bot.log",
        help="Path to application log file",
    )
    return parser


def print_request_summary(order_request: OrderRequest) -> None:
    print("\nOrder Request Summary")
    print("---------------------")
    print(f"Symbol      : {order_request.symbol}")
    print(f"Side        : {order_request.side}")
    print(f"Order Type  : {order_request.order_type}")
    print(f"Quantity    : {order_request.quantity}")
    if order_request.price is not None:
        print(f"Price       : {order_request.price}")


def print_response_summary(result: dict) -> None:
    print("\nOrder Response")
    print("--------------")
    print(f"Order ID     : {result.get('orderId')}")
    print(f"Status       : {result.get('status')}")
    print(f"Executed Qty : {result.get('executedQty')}")
    avg_price = result.get("avgPrice")
    print(f"Avg Price    : {avg_price if avg_price is not None else 'N/A'}")


def _prompt_until_valid(
    prompt: str,
    validator: Callable[[str], str],
    error_prefix: str,
) -> str:
    while True:
        value = input(prompt).strip()
        try:
            return validator(value)
        except ValidationError as exc:
            print(f"{error_prefix}{exc}")


def _prompt_menu(prompt: str, options: list[str], error_prefix: str) -> str:
    print(prompt)
    for idx, option in enumerate(options, start=1):
        print(f"  {idx}. {option}")

    def _validator(value: str) -> str:
        if not value.isdigit():
            raise ValidationError("Please enter a valid menu number.")
        selected = int(value)
        if selected < 1 or selected > len(options):
            raise ValidationError("Selected option is out of range.")
        return options[selected - 1]

    return _prompt_until_valid("Choose option number: ", _validator, error_prefix)


def _fill_interactive_inputs(args: argparse.Namespace) -> None:
    print("\nInteractive Order Entry")
    print("-----------------------")
    print("Press Enter to accept prompted values.")

    if not args.symbol:
        args.symbol = _prompt_until_valid(
            "Symbol (e.g. BTCUSDT): ",
            validate_symbol,
            "Invalid symbol: ",
        )
    if not args.side:
        args.side = _prompt_menu("Order side:", sorted(VALID_SIDES), "Invalid side: ")
    if not args.order_type:
        args.order_type = _prompt_menu(
            "Order type:", sorted(VALID_ORDER_TYPES), "Invalid order type: "
        )
    if not args.quantity:
        args.quantity = _prompt_until_valid(
            "Quantity: ",
            lambda raw: str(validate_positive_decimal("Quantity", raw)),
            "Invalid quantity: ",
        )

    normalized_order_type = validate_order_type(args.order_type)

    if normalized_order_type == "LIMIT" and not args.price:
        args.price = _prompt_until_valid(
            "Price: ",
            lambda raw: str(validate_positive_decimal("Price", raw)),
            "Invalid price: ",
        )


def _validate_required_non_interactive(args: argparse.Namespace) -> None:
    missing = []
    if not args.symbol:
        missing.append("--symbol")
    if not args.side:
        missing.append("--side")
    if not args.order_type:
        missing.append("--type")
    if not args.quantity:
        missing.append("--quantity")

    if missing:
        raise ValidationError(
            "Missing required arguments in command mode: " + ", ".join(missing)
        )


def parse_request(args: argparse.Namespace) -> OrderRequest:
    if args.symbol is None:
        raise ValidationError("Symbol is required.")
    if args.side is None:
        raise ValidationError("Side is required.")
    if args.order_type is None:
        raise ValidationError("Order type is required.")
    if args.quantity is None:
        raise ValidationError("Quantity is required.")

    symbol = validate_symbol(args.symbol)
    side = validate_side(args.side)
    order_type = validate_order_type(args.order_type)
    quantity = validate_positive_decimal("Quantity", args.quantity)
    price = validate_price_for_order(order_type, args.price)

    return OrderRequest(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
    )


def ensure_credentials(api_key: str | None, api_secret: str | None) -> None:
    if not api_key or not api_secret:
        raise ConfigurationError(
            "Missing API credentials. Provide --api-key/--api-secret or set "
            "BINANCE_API_KEY and BINANCE_API_SECRET."
        )


def main() -> int:
    # Load local .env if present so users can run without exporting vars manually.
    load_dotenv(dotenv_path=Path(__file__).with_name(".env"))

    parser = build_parser()
    args = parser.parse_args()

    configure_logging(Path(args.log_file))
    logger = logging.getLogger("cli")

    try:
        if args.interactive:
            _fill_interactive_inputs(args)
        else:
            _validate_required_non_interactive(args)

        ensure_credentials(args.api_key, args.api_secret)
        request = parse_request(args)
        print_request_summary(request)

        client = BinanceFuturesTestnetClient(
            api_key=args.api_key,
            api_secret=args.api_secret,
            base_url=args.base_url,
        )

        result = place_order(client, request)
        print_response_summary(result)
        print("\nResult: SUCCESS - Order placed successfully.")
        logger.info("Order placement successful | orderId=%s", result.get("orderId"))
        return 0

    except (ValidationError, ConfigurationError) as exc:
        print(f"\nResult: FAILED - {exc}")
        logger.error("Input/config error: %s", exc)
        return 2
    except ApiError as exc:
        print(f"\nResult: FAILED - API error: {exc}")
        logger.error("API error: %s", exc)
        return 3
    except NetworkError as exc:
        print(f"\nResult: FAILED - Network error: {exc}")
        logger.error("Network error: %s", exc)
        return 4
    except Exception as exc:  # pragma: no cover - unexpected runtime safety net
        print(f"\nResult: FAILED - Unexpected error: {exc}")
        logger.exception("Unexpected error")
        return 1


if __name__ == "__main__":
    sys.exit(main())
