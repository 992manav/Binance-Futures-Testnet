"""Lightweight desktop UI for placing Binance Futures Testnet orders."""

from __future__ import annotations

import logging
import os
import tkinter as tk
from decimal import Decimal
from pathlib import Path
from tkinter import messagebox

from dotenv import load_dotenv

from bot.client import BinanceFuturesTestnetClient
from bot.exceptions import ApiError, ConfigurationError, NetworkError, ValidationError
from bot.logging_config import configure_logging
from bot.orders import OrderRequest, place_order
from bot.validators import (
    validate_order_type,
    validate_positive_decimal,
    validate_price_for_order,
    validate_side,
    validate_symbol,
)

BASE_URL = "https://testnet.binancefuture.com"


class TradingBotUI:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Trading Bot - Binance Futures Testnet")
        self.root.geometry("640x530")

        load_dotenv(dotenv_path=Path(__file__).with_name(".env"))
        configure_logging(Path("logs/ui.log"))
        self.logger = logging.getLogger("ui")

        self.symbol_var = tk.StringVar(value="BTCUSDT")
        self.side_var = tk.StringVar(value="BUY")
        self.type_var = tk.StringVar(value="MARKET")
        self.quantity_var = tk.StringVar(value="0.002")
        self.price_var = tk.StringVar(value="")
        self.api_key_var = tk.StringVar(value=os.getenv("BINANCE_API_KEY", ""))
        self.api_secret_var = tk.StringVar(value=os.getenv("BINANCE_API_SECRET", ""))
        self.base_url_var = tk.StringVar(value=BASE_URL)

        self._build_form()
        self._toggle_price_state()

    def _build_form(self) -> None:
        frame = tk.Frame(self.root, padx=12, pady=12)
        frame.pack(fill=tk.BOTH, expand=True)

        self._row(frame, 0, "Symbol", tk.Entry(frame, textvariable=self.symbol_var, width=32))

        side_menu = tk.OptionMenu(frame, self.side_var, "BUY", "SELL")
        side_menu.config(width=10)
        self._row(frame, 1, "Side", side_menu)

        type_menu = tk.OptionMenu(frame, self.type_var, "MARKET", "LIMIT")
        type_menu.config(width=10)
        self.type_var.trace_add("write", lambda *_: self._toggle_price_state())
        self._row(frame, 2, "Order Type", type_menu)

        self._row(frame, 3, "Quantity", tk.Entry(frame, textvariable=self.quantity_var, width=32))

        self.price_entry = tk.Entry(frame, textvariable=self.price_var, width=32)
        self._row(frame, 4, "Price (LIMIT)", self.price_entry)

        self._row(frame, 5, "API Key", tk.Entry(frame, textvariable=self.api_key_var, width=48))
        self._row(
            frame,
            6,
            "API Secret",
            tk.Entry(frame, textvariable=self.api_secret_var, width=48, show="*"),
        )
        self._row(frame, 7, "Base URL", tk.Entry(frame, textvariable=self.base_url_var, width=48))

        button_frame = tk.Frame(frame)
        button_frame.grid(row=8, column=0, columnspan=2, sticky="w", pady=(10, 6))

        submit_btn = tk.Button(button_frame, text="Place Order", command=self.submit_order)
        submit_btn.pack(side=tk.LEFT)

        clear_btn = tk.Button(button_frame, text="Clear Output", command=self._clear_output)
        clear_btn.pack(side=tk.LEFT, padx=(8, 0))

        self.output = tk.Text(frame, height=16, width=75)
        self.output.grid(row=9, column=0, columnspan=2, sticky="nsew", pady=(8, 0))

        frame.grid_columnconfigure(1, weight=1)
        frame.grid_rowconfigure(9, weight=1)

    @staticmethod
    def _row(frame: tk.Frame, row: int, label: str, widget: tk.Widget) -> None:
        tk.Label(frame, text=label, anchor="w", width=16).grid(
            row=row,
            column=0,
            sticky="w",
            pady=3,
        )
        widget.grid(row=row, column=1, sticky="w", pady=3)

    def _toggle_price_state(self) -> None:
        if self.type_var.get().upper() == "LIMIT":
            self.price_entry.config(state="normal")
        else:
            self.price_entry.delete(0, tk.END)
            self.price_entry.config(state="disabled")

    def _clear_output(self) -> None:
        self.output.delete("1.0", tk.END)

    def _append(self, text: str) -> None:
        self.output.insert(tk.END, text + "\n")
        self.output.see(tk.END)

    def _build_request(self) -> OrderRequest:
        symbol = validate_symbol(self.symbol_var.get())
        side = validate_side(self.side_var.get())
        order_type = validate_order_type(self.type_var.get())
        quantity = validate_positive_decimal("Quantity", self.quantity_var.get())
        price = validate_price_for_order(order_type, self.price_var.get() or None)

        return OrderRequest(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=Decimal(str(quantity)),
            price=Decimal(str(price)) if price is not None else None,
        )

    def submit_order(self) -> None:
        try:
            api_key = self.api_key_var.get().strip()
            api_secret = self.api_secret_var.get().strip()
            if not api_key or not api_secret:
                raise ConfigurationError("API key and secret are required.")

            request = self._build_request()
            client = BinanceFuturesTestnetClient(
                api_key=api_key,
                api_secret=api_secret,
                base_url=self.base_url_var.get().strip() or BASE_URL,
            )
            result = place_order(client, request)

            self._append("Order Request Summary")
            self._append(f"  Symbol: {request.symbol}")
            self._append(f"  Side: {request.side}")
            self._append(f"  Type: {request.order_type}")
            self._append(f"  Quantity: {request.quantity}")
            if request.price is not None:
                self._append(f"  Price: {request.price}")

            self._append("Order Response")
            self._append(f"  Order ID: {result.get('orderId')}")
            self._append(f"  Status: {result.get('status')}")
            self._append(f"  Executed Qty: {result.get('executedQty')}")
            self._append(f"  Avg Price: {result.get('avgPrice') or 'N/A'}")
            self._append("Result: SUCCESS")
            self._append("-" * 56)

            self.logger.info("UI order success | orderId=%s", result.get("orderId"))
            messagebox.showinfo("Success", "Order placed successfully.")

        except (ValidationError, ConfigurationError) as exc:
            self.logger.error("Validation/config error: %s", exc)
            messagebox.showerror("Input Error", str(exc))
        except ApiError as exc:
            self.logger.error("API error: %s", exc)
            messagebox.showerror("API Error", str(exc))
        except NetworkError as exc:
            self.logger.error("Network error: %s", exc)
            messagebox.showerror("Network Error", str(exc))
        except Exception as exc:  # pragma: no cover
            self.logger.exception("Unexpected UI error")
            messagebox.showerror("Unexpected Error", str(exc))


def main() -> None:
    root = tk.Tk()
    TradingBotUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
