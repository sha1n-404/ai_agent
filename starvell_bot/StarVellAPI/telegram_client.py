import requests
import logging

logger = logging.getLogger("Nexus.telegram")

class TelegramClient:
    """Простой клиент для отправки уведомлений в Telegram через Bot API."""

    def __init__(self, token: str, chat_id: str):
        self.token = token
        self.chat_id = chat_id
        self.api_url = f"https://api.telegram.org/bot{token}/sendMessage"

    def send_message(self, text: str, parse_mode: str = "HTML"):
        """Отправляет сообщение в Telegram"""
        try:
            resp = requests.post(self.api_url, data={
                "chat_id": self.chat_id,
                "text": text,
                "parse_mode": parse_mode,
                "disable_web_page_preview": True
            }, timeout=10)
            if resp.status_code != 200:
                logger.warning(f"Telegram API вернул ошибку: {resp.text}")
        except Exception as e:
            logger.error(f"Ошибка отправки Telegram-сообщения: {e}", exc_info=True)
