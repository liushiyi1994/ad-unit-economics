"""Small standard-library client for the assignment's Ad Manager API."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


DEFAULT_BASE_URL = "https://nb-ad-manager.free.beeceptor.com"
USER_AGENT = "newsbreak-unit-economics-takehome/1.0"


@dataclass(frozen=True)
class ApiResult:
    status: int
    body: dict[str, Any]


class ApiError(RuntimeError):
    """Raised when the Ad Manager request fails or returns invalid JSON."""


def request_json(
    method: str,
    url: str,
    payload: dict[str, Any] | None = None,
    timeout: float = 30.0,
) -> ApiResult:
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    request = Request(
        url,
        data=body,
        method=method,
        headers={
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": USER_AGENT,
        },
    )

    try:
        with urlopen(request, timeout=timeout) as response:
            raw_body = response.read().decode("utf-8")
            status = response.status
    except HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace")
        raise ApiError(f"{method} {url} returned HTTP {exc.code}: {error_body}") from exc
    except URLError as exc:
        raise ApiError(f"{method} {url} failed: {exc.reason}") from exc

    try:
        decoded = json.loads(raw_body)
    except json.JSONDecodeError as exc:
        raise ApiError(f"{method} {url} returned non-JSON HTTP {status}: {raw_body}") from exc

    if not isinstance(decoded, dict):
        raise ApiError(f"{method} {url} returned a non-object JSON response")
    return ApiResult(status=status, body=decoded)


def fetch_campaigns(base_url: str = DEFAULT_BASE_URL, timeout: float = 30.0) -> ApiResult:
    """Fetch active campaign/ad metadata and daily statistics."""
    return request_json("GET", f"{base_url.rstrip('/')}/api/v1/campaigns", timeout=timeout)


def patch_ad(
    ad_id: str,
    action: str,
    reason: str,
    adjustment_percentage: float,
    base_url: str = DEFAULT_BASE_URL,
    timeout: float = 30.0,
) -> tuple[ApiResult, dict[str, Any]]:
    """Apply one strategy action and return both response and request payload."""
    payload = {
        "action": action,
        "reason": reason,
        "adjustment_percentage": adjustment_percentage,
    }
    result = request_json(
        "PATCH",
        f"{base_url.rstrip('/')}/api/v1/campaigns/{ad_id}",
        payload=payload,
        timeout=timeout,
    )
    return result, payload
