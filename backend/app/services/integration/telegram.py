from __future__ import annotations

import httpx

from backend.app.core.config import Settings
from backend.app.core.logging import get_logger


logger = get_logger(__name__)


class TelegramNotifier:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.last_error: str | None = None

    async def send(self, message: str) -> bool:
        self.last_error = None
        if not self.settings.telegram_bot_token or not self.settings.telegram_chat_id:
            logger.info("Telegram credentials are not configured; skipping message.")
            self.last_error = "Telegram credentials are not configured"
            return False
        url = f"https://api.telegram.org/bot{self.settings.telegram_bot_token}/sendMessage"
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.post(url, json={"chat_id": self.settings.telegram_chat_id, "text": message})
                response.raise_for_status()
            return True
        except httpx.HTTPStatusError as exc:
            self.last_error = exc.response.text
            logger.error("Telegram delivery failed with status %s: %s", exc.response.status_code, exc.response.text)
            return False
        except httpx.HTTPError as exc:
            self.last_error = str(exc)
            logger.error("Telegram delivery failed: %s", exc)
            return False
