"""Input validation helpers for order parameters."""

from __future__ import annotations

import logging
from decimal import Decimal, InvalidOperation
from typing import Optional

logger = logging.getLogger("trading_bot.validators")

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_LIMIT"}


class ValidationError(Exception):
    """Raised when user input fails validation."""


def validate_symbol(symbol: str) -> str:
    """Validate and normalise a trading symbol.

    Args:
        symbol: e.g. "BTCUSDT"

    Returns:
        Upper-cased symbol string.

    Raises:
        ValidationError: If the symbol is empty or contains invalid characters.
    """
    symbol = symbol.strip().upper()
    if not symbol or not symbol.isalnum():
        raise ValidationError(f"Invalid symbol: '{symbol}'. Must be alphanumeric (e.g. BTCUSDT).")
    if len(symbol) < 2:
        raise ValidationError(f"Symbol too short: '{symbol}'.")
    logger.debug("Symbol validated: %s", symbol)
    return symbol


def validate_side(side: str) -> str:
    """Validate order side.

    Args:
        side: BUY or SELL.

    Returns:
        Upper-cased side string.

    Raises:
        ValidationError: If side is not BUY or SELL.
    """
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValidationError(f"Invalid side: '{side}'. Must be one of {VALID_SIDES}.")
    logger.debug("Side validated: %s", side)
    return side


def validate_order_type(order_type: str) -> str:
    """Validate order type.

    Args:
        order_type: MARKET, LIMIT, or STOP_LIMIT.

    Returns:
        Upper-cased order type string.

    Raises:
        ValidationError: If order type is not supported.
    """
    order_type = order_type.strip().upper()
    # Allow user-friendly aliases
    order_type = order_type.replace("-", "_").replace(" ", "_")
    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Invalid order type: '{order_type}'. Must be one of {VALID_ORDER_TYPES}."
        )
    logger.debug("Order type validated: %s", order_type)
    return order_type


def validate_quantity(quantity: str | float) -> Decimal:
    """Validate and convert quantity to Decimal.

    Args:
        quantity: Positive numeric value.

    Returns:
        Decimal representation of the quantity.

    Raises:
        ValidationError: If quantity is not a positive number.
    """
    try:
        qty = Decimal(str(quantity))
    except (InvalidOperation, ValueError):
        raise ValidationError(f"Invalid quantity: '{quantity}'. Must be a positive number.")
    if qty <= 0:
        raise ValidationError(f"Quantity must be positive, got {qty}.")
    logger.debug("Quantity validated: %s", qty)
    return qty


def validate_price(price: Optional[str | float], order_type: str) -> Optional[Decimal]:
    """Validate price (required for LIMIT and STOP_LIMIT orders).

    Args:
        price: Price value (can be None for MARKET orders).
        order_type: The order type to determine if price is required.

    Returns:
        Decimal price or None for MARKET orders.

    Raises:
        ValidationError: If price is missing for LIMIT/STOP_LIMIT or invalid.
    """
    if order_type in ("LIMIT", "STOP_LIMIT"):
        if price is None:
            raise ValidationError(f"Price is required for {order_type} orders.")
        try:
            p = Decimal(str(price))
        except (InvalidOperation, ValueError):
            raise ValidationError(f"Invalid price: '{price}'. Must be a positive number.")
        if p <= 0:
            raise ValidationError(f"Price must be positive, got {p}.")
        logger.debug("Price validated: %s", p)
        return p

    # MARKET orders don't need a price
    if price is not None:
        logger.debug("Price provided for MARKET order — it will be ignored.")
    return None


def validate_stop_price(stop_price: Optional[str | float], order_type: str) -> Optional[Decimal]:
    """Validate stop price (required for STOP_LIMIT orders).

    Args:
        stop_price: Stop trigger price.
        order_type: The order type.

    Returns:
        Decimal stop price or None.

    Raises:
        ValidationError: If stop_price is missing for STOP_LIMIT.
    """
    if order_type == "STOP_LIMIT":
        if stop_price is None:
            raise ValidationError("Stop price is required for STOP_LIMIT orders.")
        try:
            sp = Decimal(str(stop_price))
        except (InvalidOperation, ValueError):
            raise ValidationError(f"Invalid stop price: '{stop_price}'. Must be a positive number.")
        if sp <= 0:
            raise ValidationError(f"Stop price must be positive, got {sp}.")
        logger.debug("Stop price validated: %s", sp)
        return sp
    return None


def validate_order_params(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: Optional[str | float] = None,
    stop_price: Optional[str | float] = None,
) -> dict:
    """Run all validations and return a clean parameter dict.

    Returns:
        Dictionary with validated order parameters.

    Raises:
        ValidationError: On any validation failure.
    """
    validated_type = validate_order_type(order_type)
    return {
        "symbol": validate_symbol(symbol),
        "side": validate_side(side),
        "order_type": validated_type,
        "quantity": validate_quantity(quantity),
        "price": validate_price(price, validated_type),
        "stop_price": validate_stop_price(stop_price, validated_type),
    }
