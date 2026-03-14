"""Binance Futures API client with rate limiting and request signing."""

import hashlib
import hmac
import os
import time
from collections import deque
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import httpx
from dotenv import load_dotenv

from bot.logging_config import setup_logger

load_dotenv()

logger = setup_logger("client")

BASE_URL = os.getenv("BINANCE_BASE_URL", "https://testnet.binancefuture.com")
API_KEY = os.getenv("BINANCE_API_KEY", "")
API_SECRET = os.getenv("BINANCE_API_SECRET", "")

MAX_REQUEST_WEIGHT_PER_MIN = 960
MAX_ORDERS_PER_MIN = 240
WINDOW_SECONDS = 60


class BinanceClientError(Exception):
    pass


class RateLimitError(Exception):
    pass


class BinanceClient:
    """HTTP client for Binance Futures API with rate limiting and HMAC-SHA256 signing."""

    def __init__(self) -> None:
        if not API_KEY or not API_SECRET:
            raise EnvironmentError("BINANCE_API_KEY and BINANCE_API_SECRET must be set in .env")

        self._api_key = API_KEY
        self._api_secret = API_SECRET
        self._base_url = BASE_URL.rstrip("/")
        self._request_timestamps = deque()
        self._order_timestamps = deque()

        self._http = httpx.Client(
            timeout=10.0,
            headers={
                "X-MBX-APIKEY": self._api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            },
        )
        logger.info("BinanceClient initialized. Base URL: %s", self._base_url)

    def _get_server_time_offset(self) -> int:
        """Fetch server time offset to prevent -1021 timestamp errors."""
        try:
            url = f"{self._base_url}/fapi/v1/time"
            response = self._http.get(url)
            server_time = response.json().get("serverTime", 0)
            local_time = int(time.time() * 1000)
            offset = server_time - local_time
            logger.debug("Server time offset: %dms", offset)
            return offset
        except Exception:
            return 0

    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Add HMAC-SHA256 signature and timestamp to parameters."""
        offset = self._get_server_time_offset()
        params["timestamp"] = int(time.time() * 1000) + offset
        query_string = urlencode(params)
        signature = hmac.new(
            self._api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _prune_window(self, dq: deque) -> None:
        """Remove old timestamps from rate limit window."""
        cutoff = time.time() - WINDOW_SECONDS
        while dq and dq[0] < cutoff:
            dq.popleft()

    def _check_rate_limit(self, is_order: bool = False) -> None:
        """Sleep if rate limits are approached."""
        now = time.time()

        self._prune_window(self._request_timestamps)
        if len(self._request_timestamps) >= MAX_REQUEST_WEIGHT_PER_MIN:
            wait = WINDOW_SECONDS - (now - self._request_timestamps[0])
            logger.warning("Request weight limit approaching. Sleeping %.2fs", wait)
            time.sleep(max(wait, 0) + 0.5)

        if is_order:
            self._prune_window(self._order_timestamps)
            if len(self._order_timestamps) >= MAX_ORDERS_PER_MIN:
                wait = WINDOW_SECONDS - (now - self._order_timestamps[0])
                logger.warning("Order rate limit approaching. Sleeping %.2fs", wait)
                time.sleep(max(wait, 0) + 0.5)

    def _record_request(self, is_order: bool = False) -> None:
        """Record timestamp for rate limit tracking."""
        now = time.time()
        self._request_timestamps.append(now)
        if is_order:
            self._order_timestamps.append(now)

    def _handle_response(self, response: httpx.Response) -> Dict[str, Any]:
        """Parse and validate HTTP response."""
        logger.debug("Response: status=%s", response.status_code)

        if response.status_code == 429:
            retry_after = response.headers.get("Retry-After", "unknown")
            raise RateLimitError(f"Rate limited (429). Retry after {retry_after}s.")

        if response.status_code == 418:
            raise RateLimitError("IP banned (418). Wait before retrying.")

        try:
            data = response.json()
        except Exception:
            response.raise_for_status()
            return {}

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            raise BinanceClientError(f"Binance API error {data.get('code')}: {data.get('msg')}")

        response.raise_for_status()
        return data

    def get(
        self, endpoint: str, params: Optional[Dict[str, Any]] = None, signed: bool = True
    ) -> Dict[str, Any]:
        """Send signed GET request."""
        params = params or {}
        if signed:
            params = self._sign(params)

        url = f"{self._base_url}{endpoint}"
        logger.debug("GET %s", url)

        self._check_rate_limit()
        try:
            response = self._http.get(url, params=params)
            self._record_request()
            return self._handle_response(response)
        except (httpx.ConnectError, httpx.TimeoutException) as exc:
            logger.error("Network error on GET: %s", exc)
            raise ConnectionError(f"Network error: {exc}") from exc

    def post(
        self, endpoint: str, params: Optional[Dict[str, Any]] = None, is_order: bool = False
    ) -> Dict[str, Any]:
        """Send signed POST request."""
        params = params or {}
        params = self._sign(params)

        url = f"{self._base_url}{endpoint}"
        logger.debug("POST %s", url)

        self._check_rate_limit(is_order=is_order)
        try:
            response = self._http.post(url, data=params)
            self._record_request(is_order=is_order)
            return self._handle_response(response)
        except (httpx.ConnectError, httpx.TimeoutException) as exc:
            logger.error("Network error on POST: %s", exc)
            raise ConnectionError(f"Network error: {exc}") from exc

    def delete(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Send signed DELETE request."""
        params = params or {}
        params = self._sign(params)

        url = f"{self._base_url}{endpoint}"
        logger.debug("DELETE %s", url)

        self._check_rate_limit()
        try:
            response = self._http.delete(url, params=params)
            self._record_request()
            return self._handle_response(response)
        except (httpx.ConnectError, httpx.TimeoutException) as exc:
            logger.error("Network error on DELETE: %s", exc)
            raise ConnectionError(f"Network error: {exc}") from exc

    def close(self) -> None:
        """Close HTTP connection."""
        self._http.close()
        logger.debug("HTTP client closed")

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
