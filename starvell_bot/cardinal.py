import asyncio
import time
import logging
import json
import os
from pathlib import Path

from StarVellAPI.account import Account
from StarVellAPI.updater.runner import Runner
from StarVellAPI.common.enums import EventTypes
from Utils.exceptions import StarVellBotException

logger = logging.getLogger("Nexus.cardinal")


class Cardinal:
    """
    Центральный класс управления StarVellBot.
    Отвечает за инициализацию аккаунта, запуск Runner и отправку уведомлений в Telegram.
    """

    def __init__(self, main_cfg, ad_cfg, ar_cfg, raw_ar_cfg, version, telegram_bot=None):
        self.main_cfg = main_cfg
        self.ad_cfg = ad_cfg
        self.ar_cfg = ar_cfg
        self.raw_ar_cfg = raw_ar_cfg
        self.version = version

        self.account = None
        self.runner = None
        self.running = False
        self.plugins = {}
        self.blacklist = set()

        self.stats = {
            "orders_processed": 0,
            "messages_sent": 0,
            "start_time": time.time(),
        }

        # aiogram-бот (AioTGBot)
        self.telegram = telegram_bot
        self._tg_ready = telegram_bot is not None

        # Память о прочитанных (ключ: f"{chat_id}:{msg_id}")
        self._read_messages = set()
        self._read_store_path = "read_messages.json"
        self._load_read_store()

    # ============================================================
    # ИНИЦИАЛИЗАЦИЯ
    # ============================================================

    def init(self):
        """Инициализация аккаунта и Telegram."""
        try:
            logger.info("🚀 StarVellBot стартует...")
            self.init_account()
            logger.info("✅ Аккаунт успешно инициализирован.")

            if self.telegram:
                self._tg_ready = True
                self._send_tg("🤖 StarVellBot успешно запущен и готов к работе!")
            else:
                logger.info("ℹ️ Telegram будет подключён позже (через start_aiogram_bot).")

            return self
        except Exception as e:
            logger.error("Ошибка инициализации: %s", e, exc_info=True)
            raise StarVellBotException(f"Ошибка инициализации: {e}")

    def init_account(self):
        """
        Инициализация аккаунта через session_id:
        - configs/_main.cfg ([StarVell] session_id)
        - резерв: session.txt
        - совместимость: StarVellAPI/session.json или ./session.json
        """
        try:
            session_id = ""

            # 1) configs/_main.cfg
            if hasattr(self.main_cfg, "get"):
                try:
                    session_id = self.main_cfg.get("StarVell", "session_id", fallback="").strip()
                except Exception:
                    session_id = ""
            elif isinstance(self.main_cfg, dict):
                sec = self.main_cfg.get("StarVell", {}) or {}
                session_id = (sec.get("session_id") or sec.get("session") or "").strip()

            # 2) session.txt
            if not session_id:
                try:
                    with open("session.txt", "r", encoding="utf-8") as f:
                        session_id = f.read().strip()
                except Exception:
                    session_id = ""

            if not session_id:
                raise StarVellBotException("❌ Не указан session_id для входа в StarVell.")

            # 3) session.json
            SESSION_FILES = [Path("StarVellAPI") / "session.json", Path("session.json")]
            session_file = next((p for p in SESSION_FILES if p.exists()), None)

            if session_file:
                self.account = self._load_session_file(session_file)
            else:
                self.account = Account(session_id=session_id)

            # 4) проверка профиля
            prof = self.account.get_profile()
            if not prof or "user" not in prof:
                raise StarVellBotException("Ошибка авторизации — проверьте session_id в configs/_main.cfg.")

            username = prof["user"].get("username") or "unknown"
            logger.info("Авторизован как %s", username)

        except StarVellBotException:
            raise
        except Exception as e:
            raise StarVellBotException(f"Ошибка инициализации аккаунта: {e}")

    def _load_session_file(self, session_file: Path):
        """Загрузка session_id из JSON-файла сессии."""
        try:
            with open(session_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            session_id = data.get("session_id") or data.get("session")
            if not session_id:
                raise StarVellBotException(f"Некорректный файл сессии: {session_file}")
            return Account(session_id=session_id)
        except Exception as e:
            raise StarVellBotException(f"Ошибка чтения файла сессии {session_file}: {e}")

    # ============================================================
    # ОСНОВНОЙ ЦИКЛ
    # ============================================================

    async def run(self):
        """Асинхронный главный цикл Runner: слушает события и уведомляет через Telegram."""
        logger.info("🔁 Запуск Runner...")

        try:
            self.running = True
            self.runner = Runner(self.account)

            async for event in self.runner.listen(delay=6.0):
                await self._handle_event(event)

        except asyncio.CancelledError:
            logger.info("Runner остановлен вручную (Ctrl+C).")

        except Exception as e:
            logger.error("💥 Ошибка во время работы Runner: %s", e, exc_info=True)
            self._send_tg(f"💥 Ошибка во время работы Runner:\n<code>{e}</code>")

        finally:
            self.running = False
            logger.info("Runner завершил работу.")

    # ============================================================
    # ОБРАБОТКА СОБЫТИЙ
    # ============================================================

    async def _handle_event(self, event):
        """Обработка входящих событий (только новые сообщения)."""
        try:
            event_type = getattr(event, "type", None)
            if event_type not in (EventTypes.NEW_MESSAGE, "new_message", "NEW_MESSAGE"):
                return

            msg = getattr(event, "message", None)
            if not msg:
                return

            msg_id = str(getattr(msg, "id", "") or "")
            chat_id = str(getattr(msg, "chat_id", "") or "")
            content = getattr(msg, "content", "") or ""
            is_system = getattr(msg, "is_system", False)

            author = (
                getattr(msg, "author_username", None)
                or getattr(msg, "author", None)
                or "???"
            )

            if not msg_id or not chat_id:
                return

            if is_system or not content.strip():
                return

            key = f"{chat_id}:{msg_id}"

            # защита от спама при старте
            uptime = time.time() - self.stats.get("start_time", time.time())
            if uptime < 3:
                self._read_messages.add(key)
                self._persist_read_store()
                return

            if key in self._read_messages:
                return

            chat_link = f"https://starvell.com/chat/{self._escape_html(chat_id)}"

            text = (
                "💬 <b>Новое сообщение</b>\n"
                f"🗂 <b>Чат:</b> <code>{self._escape_html(chat_id)}</code>\n"
                f"👤 <b>Автор:</b> <b>{self._escape_html(author)}</b>\n"
                f"🔗 <a href='{chat_link}'>Открыть чат</a>\n\n"
                f"{self._escape_html(content)[:1000]}"
            )

            await self._safe_send_tg(text)
            self.stats["messages_sent"] += 1

            self._read_messages.add(key)
            self._persist_read_store()

        except Exception as e:
            logger.error("Ошибка обработки события: %s", e, exc_info=True)

    # ============================================================
    # ВСПОМОГАТЕЛЬНОЕ: отправка в TG
    # ============================================================

    async def _safe_send_tg(self, text: str):
        """Асинхронная отправка уведомления в Telegram."""
        if not self.telegram:
            return

        try:
            tg = self.telegram

            # AioTGBot-style
            if hasattr(tg, "send_notification"):
                await tg.send_notification(text)
                return

            # aiogram.Bot-style fallback
            if hasattr(tg, "bot") and hasattr(tg.bot, "send_message"):
                admin_id = getattr(tg, "admin_id", None)
                if admin_id:
                    await tg.bot.send_message(admin_id, text, parse_mode="HTML")
                return

        except Exception as e:
            logger.warning("⚠️ Не удалось отправить сообщение в Telegram: %s", e)

    # ============================================================
    # TELEGRAM (sync)
    # ============================================================

    def _send_tg(self, text: str):
        """Безопасная отправка уведомлений в Telegram из sync-кода."""
        if not self._tg_ready or not self.telegram:
            return

        try:
            if not hasattr(self.telegram, "send_notification"):
                return

            loop = getattr(self.telegram, "loop", None)

            if loop and loop.is_running():
                asyncio.run_coroutine_threadsafe(self.telegram.send_notification(text), loop)
            else:
                asyncio.get_event_loop().create_task(self.telegram.send_notification(text))

        except Exception as e:
            logger.error("Ошибка отправки сообщения в Telegram: %s", e, exc_info=True)

    # ============================================================
    # ХРАНИЛКА ПРОЧИТАННЫХ
    # ============================================================

    def _load_read_store(self):
        if os.path.exists(self._read_store_path):
            try:
                with open(self._read_store_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, list):
                    self._read_messages = set(data)
            except Exception:
                pass

    def _persist_read_store(self):
        try:
            data = list(self._read_messages)[-1000:]
            with open(self._read_store_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    @staticmethod
    def _escape_html(text: str) -> str:
        return (
            str(text)
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )

    # ============================================================
    # ДРУГОЕ
    # ============================================================

    def stop(self):
        self.running = False
        if self.runner:
            try:
                self.runner.stop()
            except Exception:
                pass

    def get_stats(self):
        uptime_sec = int(time.time() - self.stats.get("start_time", time.time()))
        uptime_fmt = f"{uptime_sec // 3600}ч {uptime_sec % 3600 // 60}м"
        return {
            "orders_processed": self.stats.get("orders_processed", 0),
            "messages_sent": self.stats.get("messages_sent", 0),
            "uptime_formatted": uptime_fmt,
        }

    def reinit_account(self, new_session: str) -> str:
        if not new_session:
            raise StarVellBotException("Пустая сессия")

        if hasattr(self.main_cfg, "set"):
            try:
                self.main_cfg.set("StarVell", "session_id", new_session)
            except Exception:
                pass

        try:
            with open("session.txt", "w", encoding="utf-8") as f:
                f.write(new_session.strip())
        except Exception:
            pass

        self.account = Account(session_id=new_session)
        prof = self.account.get_profile()
        if not prof or "user" not in prof:
            raise StarVellBotException("Не удалось авторизоваться с новой сессией")

        username = prof["user"].get("username") or "unknown"
        self._save_session_file(Path("StarVellAPI") / "session.json", new_session)
        logger.info("✅ Сессия обновлена. Авторизован как %s", username)
        return username

    def _save_session_file(self, path: Path, session_id: str):
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"session_id": session_id}, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
