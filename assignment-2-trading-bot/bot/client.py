"""OANDA Forex API client with rate limiting and Bearer token authentication."""

import os
import time
from collections import deque
from typing import Any, Dict, Optional

import httpx
from dotenv import load_dotenv

from bot.logging_config import setup_logger

load_dotenv()

logger = setup_logger("client")

BASE_URL = os.getenv("OANDA_BASE_URL", "https://api-fxpractice.oanda.com")
API_KEY = os.getenv("OANDA_API_KEY", "")
ACCOUNT_ID = os.getenv("OANDA_ACCOUNT_ID", "")

MAX_REQUESTS_PER_MIN = 240
WINDOW_SECONDS = 60


class OANDAClientError(Exception):
    pass


class RateLimitError(Exception):
    pass


class OANDAClient:

    def __init__(self) -> None:
        if not API_KEY or not ACCOUNT_ID:
            raise EnvironmentError("OANDA_API_KEY and OANDA_ACCOUNT_ID must be set in .env")

        self._api_key = API_KEY
        self._account_id = ACCOUNT_ID
        self._base_url = BASE_URL.rstrip("/")
        self._request_timestamps = deque()

        self._http = httpx.Client(
            timeout=10.0,
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
                "Accept-Datetime-Format": "UNIX",
            },
        )
        logger.info("OANDAClient initialized. Base URL: %s | Account: %s", self._base_url, self._account_id)

    def _prune_window(self, dq: deque) -> None:
        cutoff = time.time() - WINDOW_SECONDS
        while dq and dq[0] < cutoff:
            dq.popleft()

    def _check_rate_limit(self) -> None:
        now = time.time()
        self._prune_window(self._request_timestamps)
        
        if len(self._request_timestamps) >= MAX_REQUESTS_PER_MIN:
            wait = WINDOW_SECONDS - (now - self._request_timestamps[0])
            logger.warning("Rate limit approaching. Sleeping %.2fs", wait)
            time.sleep(max(wait, 0) + 0.5)

    def _record_request(self) -> None:
        self._request_timestamps.append(time.time())

    def _handle_response(self, response: httpx.Response) -> Dict[str, Any]:
        logger.debug("Response: status=%s", response.status_code)

        if response.status_code == 429:
            retry_after = response.headers.get("Retry-After", "unknown")
            raise RateLimitError(f"Rate limited (429). Retry after {retry_after}s.")

        try:
            data = response.json()
        except Exception:
            response.raise_for_status()
            return {}

        if isinstance(data, dict) and "errorMessage" in data:
            raise OANDAClientError(f"OANDA API error: {data.get('errorMessage')}")

        if response.status_code >= 400:
            response.raise_for_status()

        return data

    def post(self, endpoint: str, json_data: Dict[str, Any]) -> Dict[str, Any]:
        url = f"{self._base_url}{endpoint}"
        logger.debug("POST %s", url)
        logger.debug("Payload: %s", json_data)

        self._check_rate_limit()
        try:
            response = self._http.post(url, json=json_data)
            self._record_request()
            return self._handle_response(response)
        except (httpx.ConnectError, httpx.TimeoutException) as exc:
            logger.error("Network error on POST: %s", exc)
            raise ConnectionError(f"Network error: {exc}") from exc

    def get(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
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

    def delete(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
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
        self._http.close()
        logger.debug("HTTP client closed")
