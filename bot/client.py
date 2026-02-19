"""Binance Futures Testnet API client wrapper.

Handles authentication (HMAC-SHA256 signing), request construction,
and low-level HTTP communication with the Binance Futures Testnet.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

logger = logging.getLogger("trading_bot.client")

TESTNET_BASE_URL = "https://testnet.binancefuture.com"


class BinanceClientError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, status_code: int, code: int, message: str) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(f"HTTP {status_code} – Binance error {code}: {message}")


class BinanceNetworkError(Exception):
    """Raised on network / connectivity failures."""


class BinanceClient:
    """Thin wrapper around the Binance Futures Testnet REST API.

    Usage::

        client = BinanceClient(api_key="...", api_secret="...")
        resp = client.place_order(symbol="BTCUSDT", side="BUY",
                                  order_type="MARKET", quantity="0.001")
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = TESTNET_BASE_URL,
        recv_window: int = 5000,
        timeout: int = 10,
    ) -> None:
        if not api_key or not api_secret:
            raise ValueError("API key and secret must be provided.")

        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.recv_window = recv_window
        self.timeout = timeout

        self._session = requests.Session()
        self._session.headers.update({
            "X-MBX-APIKEY": self.api_key,
            "Content-Type": "application/x-www-form-urlencoded",
        })
        logger.info("BinanceClient initialised (base_url=%s)", self.base_url)

    # --------------------------------------------------------------------- #
    # Authentication helpers
    # --------------------------------------------------------------------- #
    def _timestamp(self) -> int:
        """Server-compatible millisecond timestamp."""
        return int(time.time() * 1000)

    def _sign(self, params: Dict[str, Any]) -> str:
        """Create HMAC-SHA256 signature for the given parameters."""
        query_string = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return signature

    # --------------------------------------------------------------------- #
    # Low-level request
    # --------------------------------------------------------------------- #
    def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = False,
    ) -> Dict[str, Any]:
        """Send an HTTP request to the Binance API.

        Args:
            method: HTTP method (GET, POST, DELETE, …).
            path: API endpoint path (e.g. "/fapi/v1/order").
            params: Query / body parameters.
            signed: Whether the request needs HMAC signing.

        Returns:
            Parsed JSON response dictionary.

        Raises:
            BinanceClientError: On API-level errors.
            BinanceNetworkError: On connectivity failures.
        """
        url = f"{self.base_url}{path}"
        params = dict(params or {})

        if signed:
            params["recvWindow"] = self.recv_window
            params["timestamp"] = self._timestamp()
            params["signature"] = self._sign(params)

        logger.debug("API request  → %s %s params=%s", method, path, params)

        try:
            response = self._session.request(
                method, url, params=params, timeout=self.timeout
            )
        except requests.ConnectionError as exc:
            logger.error("Network error: %s", exc)
            raise BinanceNetworkError(f"Connection failed: {exc}") from exc
        except requests.Timeout as exc:
            logger.error("Request timed out: %s", exc)
            raise BinanceNetworkError(f"Request timed out: {exc}") from exc
        except requests.RequestException as exc:
            logger.error("Request error: %s", exc)
            raise BinanceNetworkError(f"Request error: {exc}") from exc

        data = response.json() if response.text else {}
        logger.debug("API response ← %s %s", response.status_code, data)

        if response.status_code >= 400:
            code = data.get("code", response.status_code)
            msg = data.get("msg", response.reason)
            logger.error("API error: HTTP %s – code=%s msg=%s", response.status_code, code, msg)
            raise BinanceClientError(response.status_code, code, msg)

        return data

    # --------------------------------------------------------------------- #
    # Public convenience methods
    # --------------------------------------------------------------------- #
    def ping(self) -> bool:
        """Test connectivity to the API."""
        self._request("GET", "/fapi/v1/ping")
        logger.info("Ping successful.")
        return True

    def get_server_time(self) -> int:
        """Return the server time in milliseconds."""
        data = self._request("GET", "/fapi/v1/time")
        return data["serverTime"]

    def get_exchange_info(self) -> Dict[str, Any]:
        """Fetch the full exchange information (symbols, filters, etc.)."""
        return self._request("GET", "/fapi/v1/exchangeInfo")

    def get_symbol_price(self, symbol: str) -> Dict[str, Any]:
        """Get the latest price for a symbol."""
        return self._request("GET", "/fapi/v1/ticker/price", params={"symbol": symbol})

    # --------------------------------------------------------------------- #
    # Order endpoints
    # --------------------------------------------------------------------- #
    def place_order(self, **params: Any) -> Dict[str, Any]:
        """Place a new order (signed).

        Common params: symbol, side, type, quantity, price, timeInForce,
                       stopPrice, etc.

        Returns:
            Order response dict from Binance.
        """
        logger.info("Placing order: %s", params)
        return self._request("POST", "/fapi/v1/order", params=params, signed=True)

    def get_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Query a specific order's status."""
        return self._request(
            "GET",
            "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
            signed=True,
        )

    def cancel_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Cancel an active order."""
        return self._request(
            "DELETE",
            "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
            signed=True,
        )

    def get_open_orders(self, symbol: Optional[str] = None) -> list:
        """List open orders, optionally filtered by symbol."""
        params: Dict[str, Any] = {}
        if symbol:
            params["symbol"] = symbol
        return self._request("GET", "/fapi/v1/openOrders", params=params, signed=True)

    def get_account_info(self) -> Dict[str, Any]:
        """Get current account information."""
        return self._request("GET", "/fapi/v2/account", signed=True)
