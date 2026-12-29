import httpx
import pytest

from scripts.http_get import QueryError, _retry_after_seconds


def test_retry_after_seconds_reads_delay_seconds():
    response = httpx.Response(429, headers={"Retry-After": "3"})
    assert _retry_after_seconds(response) == 3.0


def test_query_error_is_runtime_error():
    with pytest.raises(QueryError):
        raise QueryError("HTTP 403")
