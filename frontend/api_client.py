"""Small async REST client used by the NiceGUI front-end."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any

import httpx


@dataclass
class ApiResponse:
    status: int
    data: dict[str, Any] = field(default_factory=dict)
    ok: bool = False
    message: str = "Request failed."
    field_errors: dict[str, Any] = field(default_factory=dict)


_transport: httpx.AsyncBaseTransport | None = None


def set_transport(transport: httpx.AsyncBaseTransport | None) -> None:
    """Set an optional transport, primarily for tests using ASGITransport."""
    global _transport
    _transport = transport


def _message(data: dict[str, Any], status: int) -> str:
    detail = data.get("detail")
    if isinstance(detail, str) and detail:
        return detail
    return "Request failed." if status else "Unexpected server response."


async def request(
    method: str,
    path: str,
    json: dict[str, Any] | None = None,
    token: str | None = None,
) -> ApiResponse:
    """Call the API and normalize both expected and unexpected responses."""
    base_url = os.getenv("API_URL", "http://127.0.0.1:8000").rstrip("/")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    try:
        async with httpx.AsyncClient(
            base_url=base_url,
            timeout=10.0,
            transport=_transport,
        ) as client:
            response = await client.request(method, path, json=json, headers=headers)
    except httpx.RequestError:
        return ApiResponse(
            status=503,
            message="Cannot reach the server. Is the API running?",
        )
    except Exception:
        return ApiResponse(status=503, message="Cannot reach the server. Is the API running?")

    try:
        payload = response.json()
    except ValueError:
        payload = {}
    data = payload if isinstance(payload, dict) else {}
    return ApiResponse(
        status=response.status_code,
        data=data,
        ok=200 <= response.status_code < 300,
        message=_message(data, response.status_code),
        field_errors=data.get("errors") if isinstance(data.get("errors"), dict) else {},
    )
