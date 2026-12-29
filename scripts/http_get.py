"""带超时、限速和有限重试的 HTTP GET。"""

from __future__ import annotations

import os
import random
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse

import httpx

RETRYABLE_STATUS = {408, 429, 502, 503, 504}
DEFAULT_TIMEOUT = 20.0
MIN_INTERVAL = 1.0
_LAST_REQUEST_AT: dict[str, float] = {}


class QueryError(RuntimeError):
    """查询失败，消息里带原因，不含密钥。"""


def _trust_env() -> bool:
    return os.environ.get("RESEARCH_COLLECT_TRUST_ENV", "1") != "0"


def _retry_after_seconds(response: httpx.Response) -> float | None:
    raw = response.headers.get("Retry-After")
    if raw is None:
        return None
    raw = raw.strip()
    try:
        seconds = float(raw)
    except ValueError:
        seconds = None
    if seconds is not None and seconds >= 0 and seconds < float("inf"):
        return seconds
    try:
        retry_at = parsedate_to_datetime(raw)
    except (TypeError, ValueError, OverflowError):
        return None
    if retry_at.tzinfo is None:
        retry_at = retry_at.replace(tzinfo=timezone.utc)
    return max(0.0, (retry_at - datetime.now(timezone.utc)).total_seconds())


def _wait_for_host(url: str) -> None:
    host = urlparse(url).netloc
    last = _LAST_REQUEST_AT.get(host)
    if last is not None:
        remain = MIN_INTERVAL - (time.monotonic() - last)
        if remain > 0:
            time.sleep(remain)
    _LAST_REQUEST_AT[host] = time.monotonic()


def get(
    url: str,
    *,
    params: dict | None = None,
    headers: dict | None = None,
    timeout: float = DEFAULT_TIMEOUT,
    attempts: int = 4,
) -> httpx.Response:
    """对同一主机限速后发送 GET，只重试可恢复失败。

    Parameters
    ----------
    url:
        完整请求地址。
    params:
        查询参数。
    headers:
        额外请求头。不要传入密钥以外的登录态。
    timeout:
        单次请求超时秒数。
    attempts:
        最多尝试次数，含第一次。
    """
    last_error: Exception | None = None
    request_headers = {"User-Agent": "research-collect/0.1"}
    if headers:
        request_headers.update(headers)

    for attempt in range(attempts):
        _wait_for_host(url)
        try:
            with httpx.Client(
                timeout=timeout,
                headers=request_headers,
                follow_redirects=True,
                trust_env=_trust_env(),
            ) as client:
                response = client.get(url, params=params)
        except (httpx.ConnectError, httpx.ReadTimeout, httpx.RemoteProtocolError, httpx.InvalidURL) as exc:
            last_error = exc
            response = None
        else:
            if response.is_success:
                return response
            if response.status_code not in RETRYABLE_STATUS:
                raise QueryError(f"HTTP {response.status_code} for {url}")
            last_error = QueryError(f"HTTP {response.status_code} for {url}")

        if attempt == attempts - 1:
            break
        hinted = _retry_after_seconds(response) if response is not None else None
        delay = hinted if hinted is not None else random.uniform(0, min(8.0, 0.5 * 2**attempt))
        time.sleep(delay)

    raise QueryError(f"query failed after retries: {url}") from last_error


def get_json(url: str, **kwargs) -> dict | list:
    """GET 并解析 JSON。"""
    response = get(url, **kwargs)
    try:
        return response.json()
    except ValueError as exc:
        raise QueryError(f"response is not JSON: {url}") from exc


def get_text(url: str, **kwargs) -> str:
    """GET 并返回文本。"""
    return get(url, **kwargs).text
