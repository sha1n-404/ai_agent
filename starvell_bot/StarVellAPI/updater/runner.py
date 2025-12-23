import asyncio
import aiohttp
import logging
from typing import Dict, List, AsyncGenerator, Optional, Any

from ..common import exceptions
from ..common.enums import EventTypes
from StarVellAPI.common import types
from .events import (
    BaseEvent,
    InitialChatEvent,
    ChatsListChangedEvent,
    NewMessageEvent,
)

from StarVellAPI.utils.next_data import get_build_id, reset_build_id

logger = logging.getLogger("StarVellAPI.runner")


class Runner:
    """
    Runner 2025:
    - список чатов берём через Next.js /_next/data/<build_id>/chat.json
    - последние сообщения проверяем через /api/messages/list (limit=1)
    - игнорируем НАШИ сообщения по authorId == my_id
    """

    def __init__(self, account):
        if not account.is_initiated:
            raise exceptions.AccountNotInitiatedError()

        if getattr(account, "runner", None):
            raise Exception("К аккаунту уже привязан Runner!")

        self.account = account
        self.account.runner = self

        self.session_cookie = getattr(account, "session_id", None)
        if not self.session_cookie:
            raise ValueError("Account не содержит session_id")

        # --- кто мы ---
        self.my_id: Optional[int] = None
        self.my_username: Optional[str] = None
        try:
            prof = account.get_profile() or {}
            user = prof.get("user") or prof.get("profile") or {}
            self.my_id = user.get("id")
            self.my_username = user.get("username")
        except Exception:
            pass

        # последние увиденные сообщения по chat_id
        self._last_seen: Dict[str, str] = {}

        # кэш чатов
        self._chats: Dict[str, dict] = {}
        self._initialized = False

        logger.info("[Runner] init ok (me=%s/%s)", self.my_id, self.my_username)

    # ------------------------------------------------------------------
    # Получение списка чатов через Next.js chat.json
    # ------------------------------------------------------------------

    async def _fetch_chats(self) -> List[dict]:
        headers = {
            "accept": "*/*",
            "accept-language": "ru,en;q=0.9",
            "referer": "https://starvell.com/chat",
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "x-nextjs-data": "1",
        }
        cookies = {
            "session": self.session_cookie,
            "starvell.theme": "dark",
            "starvell.time_zone": "Europe/Moscow",
            # иногда влияет на выдачу интерфейса
            "starvell.my_games": "1,10,11",
        }
        timeout = aiohttp.ClientTimeout(total=20)

        last_exc: Optional[Exception] = None

        for attempt in range(2):
            try:
                build_id = await get_build_id(self.session_cookie)
                url = f"https://starvell.com/_next/data/{build_id}/chat.json"

                async with aiohttp.ClientSession(headers=headers, cookies=cookies, timeout=timeout) as session:
                    async with session.get(url) as resp:
                        resp.raise_for_status()
                        data = await resp.json()

                chats = data.get("pageProps", {}).get("chats", [])
                if not isinstance(chats, list):
                    return []
                return chats

            except aiohttp.ClientResponseError as exc:
                last_exc = exc
                if exc.status == 404 and attempt == 0:
                    reset_build_id()
                    continue
                logger.error("Ошибка загрузки chat.json: %s", exc)
                return []
            except Exception as e:
                last_exc = e
                logger.error("Ошибка _fetch_chats: %s", e)
                return []

        if last_exc:
            raise last_exc
        return []

    # ------------------------------------------------------------------
    # Получение последнего сообщения чата через API
    # ------------------------------------------------------------------

    async def _fetch_last_message(self, session: aiohttp.ClientSession, chat_id: str) -> Optional[Dict[str, Any]]:
        url = "https://starvell.com/api/messages/list"
        payload = {"chatId": chat_id, "limit": 1}

        try:
            async with session.post(url, json=payload) as resp:
                resp.raise_for_status()
                data = await resp.json()
                if isinstance(data, list) and data:
                    return data[0]
        except Exception as e:
            logger.warning("Ошибка загрузки last message для %s: %s", chat_id, e)

        return None

    # ------------------------------------------------------------------
    # Основной генератор событий
    # ------------------------------------------------------------------

    async def listen(self, delay: float = 6.0) -> AsyncGenerator[BaseEvent, None]:
        headers = {
            "accept": "*/*",
            "accept-language": "ru,en;q=0.9",
            "content-type": "application/json",
            "origin": "https://starvell.com",
            "referer": "https://starvell.com/chat",
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        }
        cookies = {
            "session": self.session_cookie,
            "starvell.theme": "dark",
            "starvell.time_zone": "Europe/Moscow",
            "starvell.my_games": "1,10,11",
        }
        timeout = aiohttp.ClientTimeout(total=20)

        async with aiohttp.ClientSession(headers=headers, cookies=cookies, timeout=timeout) as session:
            while True:
                try:
                    events: List[BaseEvent] = []

                    # 1) Список чатов
                    chats = await self._fetch_chats()

                    # первичная инициализация
                    if not self._initialized:
                        logger.info("📂 Первичная инициализация Runner")
                        logger.info("Найдено чатов: %d", len(chats))

                        # кэш и initial events
                        for c in chats:
                            chat_id = str(c.get("id") or c.get("chatId") or "")
                            if not chat_id:
                                continue
                            self._chats[chat_id] = c

                            # initial chat event (events сам конвертит dict)
                            try:
                                events.append(InitialChatEvent("init", c))
                            except Exception:
                                # не критично
                                pass

                            # seed last_seen по lastMessage из chat.json
                            last = c.get("lastMessage") or {}
                            last_id = last.get("id")
                            if last_id:
                                self._last_seen[chat_id] = str(last_id)

                        self._initialized = True

                    # 2) Изменился список чатов
                    if len(chats) != len(self._chats):
                        events.append(ChatsListChangedEvent("update"))
                        self._chats = {str(c.get("id") or c.get("chatId")): c for c in chats if (c.get("id") or c.get("chatId"))}

                    # 3) Новые сообщения
                    for c in chats:
                        chat_id = str(c.get("id") or c.get("chatId") or "")
                        if not chat_id:
                            continue

                        msg = await self._fetch_last_message(session, chat_id)
                        if not msg:
                            continue

                        msg_id = str(msg.get("id") or "")
                        if not msg_id:
                            continue

                        last_seen = self._last_seen.get(chat_id)

                        # нет изменений
                        if msg_id == last_seen:
                            continue

                        # обновляем last_seen сразу, чтобы не зациклиться
                        self._last_seen[chat_id] = msg_id

                        # игнорим системные пустые
                        m_type = str(msg.get("type") or "DEFAULT").upper()
                        if m_type == "NOTIFICATION":
                            continue

                        # игнорим наши сообщения
                        author_id = msg.get("authorId")
                        if self.my_id is not None and author_id == self.my_id:
                            continue

                        # собираем Message корректно
                        try:
                            message_obj = types.Message.from_api_dict(msg, chat_id=chat_id)
                        except Exception as e:
                            logger.error("Ошибка сборки Message: %s", e)
                            continue

                        logger.info("✉️ Новое входящее сообщение в чате %s", chat_id)
                        events.append(NewMessageEvent("msg", message_obj))

                    # отдаём события наружу
                    for ev in events:
                        yield ev

                except Exception as e:
                    logger.error("Ошибка Runner: %s", e)

                await asyncio.sleep(delay)
