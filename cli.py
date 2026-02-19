#!/usr/bin/env python3
"""CLI entry point for the Binance Futures Testnet Trading Bot.

Supports both one-shot argument mode and an interactive menu.

Examples:
    # One-shot market order
    python cli.py order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

    # One-shot limit order
    python cli.py order --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.05 --price 3000

    # One-shot stop-limit order (bonus)
    python cli.py order --symbol BTCUSDT --side SELL --type STOP_LIMIT --quantity 0.001 \\
                        --price 94000 --stop-price 94500

    # Interactive mode
    python cli.py interactive

    # Check connectivity
    python cli.py ping
"""

from __future__ import annotations

import argparse
import os
import sys
from decimal import Decimal

from dotenv import load_dotenv

from bot.client import BinanceClient, BinanceClientError, BinanceNetworkError
from bot.logging_config import setup_logging
from bot.orders import (
    format_order_request_summary,
    format_order_response,
    place_order,
)
from bot.validators import ValidationError, validate_order_params

# ---------------------------------------------------------------------------
# Bootstrap
# ---------------------------------------------------------------------------
load_dotenv()  # load .env file if present
logger = setup_logging(level=os.getenv("LOG_LEVEL", "INFO"))


def _get_client() -> BinanceClient:
    """Create a BinanceClient from environment variables."""
    api_key = os.getenv("BINANCE_API_KEY", "")
    api_secret = os.getenv("BINANCE_API_SECRET", "")
    if not api_key or not api_secret:
        logger.error("BINANCE_API_KEY and BINANCE_API_SECRET must be set.")
        print("\n[ERROR] Set BINANCE_API_KEY and BINANCE_API_SECRET environment variables.")
        print("        You can also create a .env file in the project root.\n")
        sys.exit(1)
    return BinanceClient(api_key=api_key, api_secret=api_secret)


# ---------------------------------------------------------------------------
# Command handlers
# ---------------------------------------------------------------------------
def cmd_order(args: argparse.Namespace) -> None:
    """Handle the 'order' subcommand."""
    try:
        validated = validate_order_params(
            symbol=args.symbol,
            side=args.side,
            order_type=args.type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValidationError as exc:
        logger.error("Validation failed: %s", exc)
        print(f"\n[VALIDATION ERROR] {exc}\n")
        sys.exit(1)

    # Print request summary
    summary = format_order_request_summary(
        symbol=validated["symbol"],
        side=validated["side"],
        order_type=validated["order_type"],
        quantity=validated["quantity"],
        price=validated["price"],
        stop_price=validated["stop_price"],
    )
    print(summary)
    logger.info("Order request: %s", validated)

    client = _get_client()

    try:
        response = place_order(
            client=client,
            symbol=validated["symbol"],
            side=validated["side"],
            order_type=validated["order_type"],
            quantity=validated["quantity"],
            price=validated["price"],
            stop_price=validated["stop_price"],
        )
    except BinanceClientError as exc:
        logger.error("Binance API error: %s", exc)
        print(f"\n[API ERROR] {exc}\n")
        sys.exit(1)
    except BinanceNetworkError as exc:
        logger.error("Network error: %s", exc)
        print(f"\n[NETWORK ERROR] {exc}\n")
        sys.exit(1)

    # Print response
    print(format_order_response(response))
    status = response.get("status", "UNKNOWN")
    order_id = response.get("orderId", "N/A")
    if status in ("FILLED", "NEW", "PARTIALLY_FILLED"):
        print(f"[SUCCESS] Order {order_id} placed successfully (status: {status}).\n")
        logger.info("Order %s succeeded with status %s.", order_id, status)
    else:
        print(f"[INFO] Order {order_id} status: {status}.\n")
        logger.warning("Order %s returned unexpected status %s.", order_id, status)


def cmd_ping(args: argparse.Namespace) -> None:
    """Handle the 'ping' subcommand."""
    client = _get_client()
    try:
        client.ping()
        server_time = client.get_server_time()
        print(f"\n[OK] Connected to Binance Futures Testnet. Server time: {server_time}\n")
    except (BinanceClientError, BinanceNetworkError) as exc:
        print(f"\n[ERROR] {exc}\n")
        sys.exit(1)


def cmd_price(args: argparse.Namespace) -> None:
    """Handle the 'price' subcommand."""
    client = _get_client()
    try:
        data = client.get_symbol_price(args.symbol.upper())
        print(f"\n  {data['symbol']}: {data['price']}\n")
    except (BinanceClientError, BinanceNetworkError) as exc:
        print(f"\n[ERROR] {exc}\n")
        sys.exit(1)


def cmd_interactive(_args: argparse.Namespace) -> None:
    """Interactive menu-driven mode with prompts and validation messages."""
    print("\n" + "=" * 50)
    print("  Binance Futures Testnet – Interactive Mode")
    print("=" * 50)

    client = _get_client()

    while True:
        print("\n  [1] Place an order")
        print("  [2] Check current price")
        print("  [3] View open orders")
        print("  [4] Ping server")
        print("  [5] Exit")
        choice = input("\n  Select an option (1-5): ").strip()

        if choice == "1":
            _interactive_order(client)
        elif choice == "2":
            _interactive_price(client)
        elif choice == "3":
            _interactive_open_orders(client)
        elif choice == "4":
            cmd_ping(argparse.Namespace())
        elif choice == "5":
            print("\n  Goodbye!\n")
            break
        else:
            print("  Invalid choice. Please enter 1–5.")


def _interactive_order(client: BinanceClient) -> None:
    """Guided order placement with input prompts."""
    print("\n  --- Place a New Order ---")
    symbol = input("  Symbol (e.g. BTCUSDT): ").strip()
    side = input("  Side (BUY/SELL): ").strip()
    order_type = input("  Order type (MARKET/LIMIT/STOP_LIMIT): ").strip()
    quantity = input("  Quantity: ").strip()
    price = None
    stop_price = None

    otype = order_type.upper().replace("-", "_").replace(" ", "_")
    if otype in ("LIMIT", "STOP_LIMIT"):
        price = input("  Price: ").strip()
    if otype == "STOP_LIMIT":
        stop_price = input("  Stop Price: ").strip()

    try:
        validated = validate_order_params(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )
    except ValidationError as exc:
        print(f"\n  [VALIDATION ERROR] {exc}\n")
        return

    summary = format_order_request_summary(
        symbol=validated["symbol"],
        side=validated["side"],
        order_type=validated["order_type"],
        quantity=validated["quantity"],
        price=validated["price"],
        stop_price=validated["stop_price"],
    )
    print(summary)

    confirm = input("  Confirm order? (y/N): ").strip().lower()
    if confirm != "y":
        print("  Order cancelled.")
        return

    try:
        response = place_order(
            client=client,
            symbol=validated["symbol"],
            side=validated["side"],
            order_type=validated["order_type"],
            quantity=validated["quantity"],
            price=validated["price"],
            stop_price=validated["stop_price"],
        )
    except BinanceClientError as exc:
        print(f"\n  [API ERROR] {exc}\n")
        return
    except BinanceNetworkError as exc:
        print(f"\n  [NETWORK ERROR] {exc}\n")
        return

    print(format_order_response(response))
    status = response.get("status", "UNKNOWN")
    order_id = response.get("orderId", "N/A")
    if status in ("FILLED", "NEW", "PARTIALLY_FILLED"):
        print(f"  [SUCCESS] Order {order_id} placed (status: {status}).\n")
    else:
        print(f"  [INFO] Order {order_id} status: {status}.\n")


def _interactive_price(client: BinanceClient) -> None:
    """Fetch current price interactively."""
    symbol = input("  Symbol (e.g. BTCUSDT): ").strip().upper()
    try:
        data = client.get_symbol_price(symbol)
        print(f"\n  {data['symbol']}: {data['price']}\n")
    except (BinanceClientError, BinanceNetworkError) as exc:
        print(f"\n  [ERROR] {exc}\n")


def _interactive_open_orders(client: BinanceClient) -> None:
    """Display open orders interactively."""
    symbol = input("  Symbol (leave blank for all): ").strip().upper() or None
    try:
        orders = client.get_open_orders(symbol=symbol)
        if not orders:
            print("\n  No open orders.\n")
            return
        for o in orders:
            print(
                f"  {o['orderId']}  {o['symbol']}  {o['side']}  "
                f"{o['type']}  qty={o['origQty']}  price={o['price']}  "
                f"status={o['status']}"
            )
        print()
    except (BinanceClientError, BinanceNetworkError) as exc:
        print(f"\n  [ERROR] {exc}\n")


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    """Construct the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet Trading Bot – place MARKET, LIMIT, and STOP_LIMIT orders.",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # --- order ---
    order_parser = subparsers.add_parser("order", help="Place a single order")
    order_parser.add_argument("-s", "--symbol", required=True, help="Trading pair (e.g. BTCUSDT)")
    order_parser.add_argument("--side", required=True, choices=["BUY", "SELL"], help="Order side")
    order_parser.add_argument(
        "-t",
        "--type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_LIMIT"],
        help="Order type",
    )
    order_parser.add_argument("-q", "--quantity", required=True, help="Order quantity")
    order_parser.add_argument("-p", "--price", default=None, help="Limit price (required for LIMIT / STOP_LIMIT)")
    order_parser.add_argument("--stop-price", default=None, help="Stop trigger price (required for STOP_LIMIT)")
    order_parser.set_defaults(func=cmd_order)

    # --- ping ---
    ping_parser = subparsers.add_parser("ping", help="Test connectivity to the API")
    ping_parser.set_defaults(func=cmd_ping)

    # --- price ---
    price_parser = subparsers.add_parser("price", help="Get current price of a symbol")
    price_parser.add_argument("symbol", help="Trading pair (e.g. BTCUSDT)")
    price_parser.set_defaults(func=cmd_price)

    # --- interactive ---
    interactive_parser = subparsers.add_parser("interactive", help="Interactive menu mode")
    interactive_parser.set_defaults(func=cmd_interactive)

    return parser


def main() -> None:
    """Main entry point."""
    parser = build_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    args.func(args)


if __name__ == "__main__":
    main()
