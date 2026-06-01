from __future__ import annotations

from secrets import compare_digest
from typing import Annotated

from fastapi import Depends, Header, HTTPException, WebSocket, status

from backend.app.core.config import Settings, get_settings


def is_operator_api_key_valid(settings: Settings, supplied_key: str | None) -> bool:
    if not settings.operator_api_key:
        return True
    if not supplied_key:
        return False
    return compare_digest(supplied_key, settings.operator_api_key)


async def require_operator_api_key(
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
    settings: Settings = Depends(get_settings),
) -> None:
    if is_operator_api_key_valid(settings, x_api_key):
        return
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing operator API key",
    )


async def websocket_operator_api_key_allowed(websocket: WebSocket) -> bool:
    settings = get_settings()
    supplied_key = websocket.query_params.get("api_key")
    if is_operator_api_key_valid(settings, supplied_key):
        return True
    await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
    return False
