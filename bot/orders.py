"""Order placement logic.

Translates validated user input into Binance API calls and returns
formatted results.
"""

from __future__ import annotations

import logging
from decimal import Decimal
from typing import Any, Dict, Optional

from bot.client import BinanceClient

logger = logging.getLogger("trading_bot.orders")


def _fmt(value: Any) -> str:
    """Format a Decimal / float to a clean string (no trailing zeros)."""
    if isinstance(value, Decimal):
        # Normalize removes trailing zeros while preserving the value
        return format(value.normalize(), "f")
    return str(value)


def build_order_params(
    symbol: str,
    side: str,
    order_type: str,
    quantity: Decimal,
    price: Optional[Decimal] = None,
    stop_price: Optional[Decimal] = None,
    time_in_force: str = "GTC",
) -> Dict[str, str]:
    """Build the parameter dict expected by the Binance API.

    Args:
        symbol: Trading pair, e.g. "BTCUSDT".
        side: "BUY" or "SELL".
        order_type: "MARKET", "LIMIT", or "STOP_LIMIT".
        quantity: Order quantity.
        price: Limit price (required for LIMIT / STOP_LIMIT).
        stop_price: Stop trigger price (required for STOP_LIMIT).
        time_in_force: Default "GTC" for limit orders.

    Returns:
        Parameter dictionary ready for ``BinanceClient.place_order``.
    """
    # Map our internal type names to Binance API type values
    api_type_map = {
        "MARKET": "MARKET",
        "LIMIT": "LIMIT",
        "STOP_LIMIT": "STOP",  # Binance Futures uses "STOP" for stop-limit
    }

    params: Dict[str, str] = {
        "symbol": symbol,
        "side": side,
        "type": api_type_map[order_type],
        "quantity": _fmt(quantity),
    }

    if order_type in ("LIMIT", "STOP_LIMIT"):
        params["price"] = _fmt(price)
        params["timeInForce"] = time_in_force

    if order_type == "STOP_LIMIT":
        params["stopPrice"] = _fmt(stop_price)

    return params


def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: Decimal,
    price: Optional[Decimal] = None,
    stop_price: Optional[Decimal] = None,
) -> Dict[str, Any]:
    """Validate, build, send, and return an order.

    Args:
        client: Authenticated BinanceClient instance.
        symbol: Trading pair.
        side: BUY or SELL.
        order_type: MARKET, LIMIT, or STOP_LIMIT.
        quantity: Order quantity.
        price: Limit price.
        stop_price: Stop trigger price (STOP_LIMIT only).

    Returns:
        Full order response dict from Binance.
    """
    params = build_order_params(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
        stop_price=stop_price,
    )

    logger.info("Order request summary: %s", params)
    response = client.place_order(**params)
    logger.info("Order response: %s", response)

    return response


def format_order_response(response: Dict[str, Any]) -> str:
    """Return a human-readable summary of an order response.

    Args:
        response: Raw JSON response from Binance order endpoint.

    Returns:
        Multi-line formatted string.
    """
    lines = [
        "",
        "╔══════════════════════════════════════════════╗",
        "║            ORDER RESPONSE DETAILS            ║",
        "╠══════════════════════════════════════════════╣",
        f"  Order ID      : {response.get('orderId', 'N/A')}",
        f"  Client Order  : {response.get('clientOrderId', 'N/A')}",
        f"  Symbol        : {response.get('symbol', 'N/A')}",
        f"  Side          : {response.get('side', 'N/A')}",
        f"  Type          : {response.get('type', 'N/A')}",
        f"  Status        : {response.get('status', 'N/A')}",
        f"  Orig Qty      : {response.get('origQty', 'N/A')}",
        f"  Executed Qty  : {response.get('executedQty', 'N/A')}",
        f"  Avg Price     : {response.get('avgPrice', 'N/A')}",
        f"  Price         : {response.get('price', 'N/A')}",
        f"  Stop Price    : {response.get('stopPrice', 'N/A')}",
        f"  Time In Force : {response.get('timeInForce', 'N/A')}",
        f"  Update Time   : {response.get('updateTime', 'N/A')}",
        "╚══════════════════════════════════════════════╝",
        "",
    ]
    return "\n".join(lines)


def format_order_request_summary(
    symbol: str,
    side: str,
    order_type: str,
    quantity: Decimal,
    price: Optional[Decimal] = None,
    stop_price: Optional[Decimal] = None,
) -> str:
    """Return a human-readable summary of the order request before sending.

    Returns:
        Multi-line formatted string.
    """
    lines = [
        "",
        "╔══════════════════════════════════════════════╗",
        "║            ORDER REQUEST SUMMARY             ║",
        "╠══════════════════════════════════════════════╣",
        f"  Symbol        : {symbol}",
        f"  Side          : {side}",
        f"  Order Type    : {order_type}",
        f"  Quantity      : {_fmt(quantity)}",
    ]
    if price is not None:
        lines.append(f"  Price         : {_fmt(price)}")
    if stop_price is not None:
        lines.append(f"  Stop Price    : {_fmt(stop_price)}")
    lines += [
        "╚══════════════════════════════════════════════╝",
        "",
    ]
    return "\n".join(lines)
