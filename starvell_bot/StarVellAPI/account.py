# account.py
"""
Рабочий клиент StarVell API.

session_id теперь берётся из файла конфигурации:
    starvell_bot/config/_main.cfg

Минимальный набор методов:
- health_check()
- get_profile()
- get_messages(chat_id, limit=100)
- send_typing(chat_id)
- send_message(chat_id, content)

А также вспомогательный метод get_new_messages(), который:
- имитирует поведение простого поллинга
- возвращает только НОВЫЕ сообщения с последнего вызова.

Дополнительно:
- load_session_from_config() — читает session_id из config/_main.cfg
- Account.from_config() — создаёт Account на основе config/_main.cfg
- test_account() — тестирует аккаунт по session_id
"""

import logging
import requests
import time
import json
from typing import Dict, Any, List, Optional, Set, Union
from pathlib import Path

logger = logging.getLogger("Nexus.account")

BASE_URL = "https://starvell.com"
API_URL = f"{BASE_URL}/api"

DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (starvell-api/1.0)",
    "Accept": "application/json, text/plain, */*",
    "Content-Type": "application/json",
}

# ---------------------------------------------------------------------------
# 🗂 ПУТИ ПРОЕКТА
# ---------------------------------------------------------------------------

# Папка, где лежит этот файл (обычно: starvell_bot/StarVellAPI)
CURRENT_DIR = Path(__file__).resolve().parent

# Корень проекта starvell_bot (на уровень выше CURRENT_DIR)
PROJECT_ROOT = CURRENT_DIR.parent

# Путь к конфигу: starvell_bot/config/_main.cfg
CONFIG_PATH = PROJECT_ROOT / "configs" / "_main.cfg"


# ---------------------------------------------------------------------------
# 💾 РАБОТА С КОНФИГОМ / СЕССИЕЙ
# ---------------------------------------------------------------------------

def load_session_from_config(cfg_path: Union[Path, str] = CONFIG_PATH) -> str:
    """
    Ищет session_id в файле конфигурации (по умолчанию starvell_bot/config/_main.cfg).

    Ожидается строка вида:
        session_id = <значение>

    Поддерживаются варианты ключа:
        session_id / session / starvell_session_id
    Регистр ключа игнорируется.
    Остальные параметры и секции [section] игнорируются.
    """
    p = Path(cfg_path)

    if not p.exists():
        raise FileNotFoundError(f"Файл конфигурации не найден: {p}")

    session_id: Optional[str] = None

    with p.open("r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()

            # Пропускаем пустые строки и комментарии
            if not line or line.startswith("#") or line.startswith(";"):
                continue

            # Пропускаем секции [name]
            if line.startswith("[") and line.endswith("]"):
                continue

            if "=" not in line:
                continue

            key, value = line.split("=", 1)
            key = key.strip().lower()
            value = value.strip()

            if key in ("session_id", "session", "starvell_session_id"):
                if not value:
                    raise ValueError(f"В конфиге {p} параметр {key} пустой")
                session_id = value
                break

    if not session_id:
        raise ValueError(f"В конфиге {p} не найден параметр session_id/session/starvell_session_id")

    return session_id


def save_session_to_file(session_id: str, filename: Optional[Union[str, Path]] = None) -> bool:
    """
    Сохраняет session_id в JSON-файл (по умолчанию PROJECT_ROOT/session.json).

    Это может использоваться для интеграции с JavaScript или другими языками.
    Если папки нет — создаёт её автоматически.
    """
    try:
        target_path = PROJECT_ROOT / "session.json" if filename is None else Path(filename)

        # создаём каталог, если его нет
        target_path.parent.mkdir(parents=True, exist_ok=True)

        data = {"session_id": session_id}
        target_path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        print(f"✅ Session ID сохранён в {target_path}")
        return True
    except Exception as e:
        print(f"❌ Ошибка сохранения session: {e}")
        return False


# ---------------------------------------------------------------------------
# 🧠 КЛАСС ACCOUNT
# ---------------------------------------------------------------------------

class Account:
    @classmethod
    def from_config(cls, cfg_path: Union[Path, str] = CONFIG_PATH, timeout: float = 10.0) -> "Account":
        """
        Создаёт Account, автоматически читая session_id из config/_main.cfg (или указанного файла).
        Все будущие тесты могут использовать этот метод, чтобы всегда брать сессию из конфига.
        """
        session_id = load_session_from_config(cfg_path)
        return cls(session_id=session_id, timeout=timeout)

    @classmethod
    def load_from_file(cls, path: Union[Path, str]) -> "Account":
        """
        Загружает session_id из JSON-файла (формата {"session_id": "..."})
        и возвращает готовый, авторизованный Account.

        Это альтернативный способ, если сессия сохранена не в config/_main.cfg,
        а в отдельном JSON (например, через save_session_to_file()).
        """
        p = Path(path)
        if not p.exists():
            raise FileNotFoundError(f"Файл сессии не найден: {p}")

        with p.open("r", encoding="utf-8") as f:
            data = json.load(f)

        session_id = data.get("session_id")
        if not session_id:
            raise ValueError(f"session_id не найден в {p}")

        acc = cls(session_id=session_id)
        prof = acc.get_profile()
        if not prof or "user" not in prof:
            raise RuntimeError("Ошибка авторизации — session_id недействителен")
        return acc

    def __init__(self, session_id: str, timeout: float = 10.0):
        self.timeout = timeout
        self.session_id = (session_id or "").strip()
        if not self.session_id:
            raise ValueError("session_id обязателен для Account")

        # HTTP-сессия с кукой авторизации
        self._s = requests.Session()
        self._s.headers.update(DEFAULT_HEADERS)
        # Важно: кука называется "session" и домен starvell.com
        self._s.cookies.set("session", self.session_id, domain="starvell.com", path="/")

        self.user_id: Optional[int] = None
        self.username: Optional[str] = None
        self.is_initiated: bool = False

        # Для get_new_messages():
        self._initialized_poll = False
        self._chats_to_poll: Set[str] = set()
        self._last_seen_by_chat: Dict[str, Set[str]] = {}

    # ---- базовые методы HTTP API ----

    def health_check(self) -> bool:
        try:
            r = self._s.get(f"{API_URL}/health-check", timeout=self.timeout)
            return r.status_code == 200
        except Exception:
            return False

    def get_profile(self) -> Optional[Dict[str, Any]]:
        try:
            r = self._s.get(f"{API_URL}/users-profile", timeout=self.timeout)
            if r.status_code == 200:
                data = r.json()
                if isinstance(data, dict) and "user" in data:
                    self.user_id = data["user"].get("id")
                    self.username = data["user"].get("username")
                    self.is_initiated = True
                return data
            else:
                # Дебаг-печать без падения
                try:
                    logger.debug("profile status %s %s", r.status_code, r.json())
                except Exception:
                    logger.debug("profile status %s %s", r.status_code, r.text[:400])
                return None
        except Exception as e:
            logger.error("get_profile err: %s", e)
            return None

    def get_my_lots(self) -> dict:
        """
        Возвращает список активных лотов пользователя с сайта starvell.com.
        Парсит HTML и извлекает JSON из <script id="__NEXT_DATA__">...</script>.
        """
        try:
            if not self.user_id:
                if not self.get_profile():
                    logger.error("get_my_lots: не удалось получить user_id")
                    return {"offers": []}

            url = f"{BASE_URL}/users/{self.user_id}"
            r = self._s.get(url, timeout=self.timeout)

            if r.status_code != 200:
                logger.error(f"Ошибка при получении лотов: {r.status_code}")
                return {"offers": []}

            html = r.text
            marker = '<script id="__NEXT_DATA__" type="application/json">'
            idx = html.find(marker)
            if idx == -1:
                logger.warning("Маркер __NEXT_DATA__ не найден на странице пользователя")
                return {"offers": []}

            json_start = html.find("{", idx)
            if json_start == -1:
                logger.warning("Не найден старт JSON после маркера __NEXT_DATA__")
                return {"offers": []}

            json_end = html.find("</script>", json_start)
            if json_end == -1:
                logger.warning("Не найден конец JSON-блока __NEXT_DATA__")
                return {"offers": []}

            raw_json = html[json_start:json_end]
            data = json.loads(raw_json)

            # Разбираем данные страницы
            page_props = data.get("props", {}).get("pageProps", {})
            categories = page_props.get("categoriesWithOffers", [])
            offers_list: List[Dict[str, Any]] = []

            for category in categories:
                offers = category.get("offers", [])
                for offer in offers:
                    offer_id = offer.get("id")
                    price = offer.get("price")
                    availability = offer.get("availability")
                    brief = (
                        (offer.get("descriptions") or {})
                        .get("rus", {})
                        .get("briefDescription")
                    )
                    attrs = offer.get("attributes", [])
                    labels = [a.get("valueLabel") for a in attrs if a.get("valueLabel")]

                    title_parts = [p for p in [brief, *labels] if p]
                    title = ", ".join(title_parts) if title_parts else None

                    offers_list.append(
                        {
                            "id": offer_id,
                            "title": title,
                            "availability": availability,
                            "price": price,
                            "url": f"https://starvell.com/offers/{offer_id}" if offer_id else None,
                        }
                    )

            return {"offers": offers_list}

        except Exception as e:
            logger.error(f"get_my_lots err: {e}", exc_info=True)
            return {"offers": []}

    def get_messages(self, chat_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        payload = {"chatId": chat_id, "limit": limit}
        try:
            r = self._s.post(f"{API_URL}/messages/list", json=payload, timeout=self.timeout)
            if r.status_code == 200:
                js = r.json()
                if isinstance(js, list):
                    return js
                if isinstance(js, dict):
                    for k in ("items", "messages", "data"):
                        if k in js and isinstance(js[k], list):
                            return js[k]
                return []
            return []
        except Exception:
            return []

    def send_typing(self, chat_id: str) -> bool:
        payload = {"chatId": chat_id, "isTyping": True}
        try:
            r = self._s.post(f"{API_URL}/chats/send-typing", json=payload, timeout=self.timeout)
            return r.status_code in (200, 204)
        except Exception:
            return False

    def send_message(self, chat_id: str, content: str) -> Optional[Dict[str, Any]]:
        payload = {"chatId": chat_id, "content": content}
        try:
            r = self._s.post(f"{API_URL}/messages/send", json=payload, timeout=self.timeout)
            if r.status_code in (200, 201):
                try:
                    js = r.json()
                    if isinstance(js, dict):
                        for k in ("message", "data", "result"):
                            if k in js and isinstance(js[k], dict):
                                return js[k]
                        if "id" in js and "content" in js:
                            return js
                    return js
                except Exception:
                    return None
            else:
                logger.warning("send_message failed %s %s", r.status_code, r.text[:400])
                return None
        except Exception as e:
            logger.error("send_message err: %s", e)
            return None

    # ---- утилита для совместимости со старым Runner ----

    def get_user_info(self) -> Optional[Dict[str, Any]]:
        """Возвращает краткую информацию о пользователе после get_profile()."""
        if self.user_id is None or self.username is None:
            prof = self.get_profile()
            if not prof:
                return None
        return {"username": self.username, "id": self.user_id}

    def get_new_messages(self) -> List[Dict[str, Any]]:
        """
        Один шаг поллинга:
        - обнаруживает новые чаты из профиля (unreadChatIds)
        - проверяет новые сообщения в известных чатах
        - возвращает ТОЛЬКО новые сообщения.

        Формат элементов:
            {
                "id",
                "content",
                "author",
                "authorId",
                "chatId",
                "createdAt",
                ...
            }
        """
        results: List[Dict[str, Any]] = []

        # Обновляем профиль и первичную инициализацию
        prof = self.get_profile()
        if not prof:
            return results

        unread = prof.get("unreadChatIds") or []
        for c in unread:
            if c not in self._chats_to_poll:
                self._chats_to_poll.add(c)
                msgs = self.get_messages(c, limit=200)
                self._last_seen_by_chat[c] = set(
                    [m.get("id") for m in msgs if m.get("id")]
                )

        # Для каждого чата получаем список сообщений и отдаём только новые
        for chat in list(self._chats_to_poll):
            msgs = self.get_messages(chat, limit=100)
            if not isinstance(msgs, list):
                continue
            try:
                msgs_sorted = sorted(
                    msgs, key=lambda x: x.get("createdAt") or "", reverse=False
                )
            except Exception:
                msgs_sorted = msgs

            seen_ids = self._last_seen_by_chat.setdefault(chat, set())
            for m in msgs_sorted:
                mid = m.get("id")
                if not mid or mid in seen_ids:
                    continue
                seen_ids.add(mid)
                # Подготовим плоский вид для Runner
                author = m.get("author") or {}
                author_username = (
                    author.get("username") if isinstance(author, dict) else None
                )
                item = {
                    "id": mid,
                    "content": m.get("content") or "",
                    "author": author_username or f"id:{m.get('authorId')}",
                    "authorId": m.get("authorId"),
                    "chatId": chat,
                    "createdAt": m.get("createdAt"),
                }
                results.append(item)

            time.sleep(0.02)  # мягкая пауза между чатами

        return results


# ---------------------------------------------------------------------------
# 🔧 ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ДЛЯ ТЕСТА
# ---------------------------------------------------------------------------

def test_account(session_id: str) -> (bool, Optional[str]):
    """Тестируем аккаунт по session_id и возвращаем (успех, username или None)."""
    try:
        account = Account(session_id=session_id)

        # Проверяем, что аккаунт работает
        if account.health_check():
            print("✅ Аккаунт доступен")
            profile = account.get_profile()
            if profile:
                print(f"✅ Профиль получен: {account.username}")
                return True, account.username
            else:
                print("❌ Не удалось получить профиль")
                return False, None
        else:
            print("❌ Аккаунт недоступен (health_check не прошёл)")
            return False, None
    except Exception as e:
        print(f"❌ Ошибка тестирования аккаунта: {e}")
        return False, None


# ---------------------------------------------------------------------------
# 🚀 ТЕСТОВЫЙ ЗАПУСК ИЗ КОНСОЛИ
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    """
    При запуске:
        python account.py

    Скрипт:
    - читает session_id из starvell_bot/config/_main.cfg
    - тестирует подключение
    """
    try:
        # 1) Читаем session_id из конфига
        session_id = load_session_from_config()
        print(f"📄 session_id успешно прочитан из {CONFIG_PATH}")

        # 2) Тестируем аккаунт
        print("🔐 Тестируем аккаунт...")
        success, username = test_account(session_id)

        if success:
            print(f"🎉 Аккаунт '{username}' успешно авторизован через config/_main.cfg")
        else:
            print("💥 Не удалось подключиться к аккаунту. Проверь session_id в config/_main.cfg")

    except Exception as e:
        print(f"❌ Ошибка при работе с конфигом или аккаунтом: {e}")
