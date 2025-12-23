"""
aiogram-бот для управления StarVellBot (объединённая версия)
Совмещает функционал двух ботов с полной поддержкой aiogram 3.x
"""

import asyncio
import logging
import os
import sys
import json
import configparser
from pathlib import Path
from typing import Dict, Optional

import aiogram
from aiogram import Bot, Dispatcher, Router, F
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import LinkPreviewOptions
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

from tg_bot import utils, CBT

logger = logging.getLogger("StarVellBot.aiogram")

from aiogram.exceptions import TelegramBadRequest

CONFIG_PATH = os.path.join("configs", "_main.cfg")
ALT_CONFIG_PATH = os.path.join("config", "_main.cfg")


async def safe_edit_message(callback: CallbackQuery, text: str, reply_markup=None):
    """Безопасное редактирование сообщений (игнорирует 'message is not modified')."""
    try:
        await callback.message.edit_text(text, reply_markup=reply_markup)
    except TelegramBadRequest as e:
        # Игнорируем ошибку, если сообщение не изменилось
        if "message is not modified" not in str(e):
            raise
        else:
            await callback.answer()  # просто закрываем "часики"


# ===== FSM States =====
class BlacklistStates(StatesGroup):
    waiting_for_ban = State()
    waiting_for_unban = State()


class TemplateStates(StatesGroup):
    waiting_for_template = State()
    waiting_for_edit = State()


class CommandStates(StatesGroup):
    waiting_for_command_name = State()
    waiting_for_command_response = State()
    waiting_for_edit_response = State()
    waiting_for_edit_notification = State()


class ProxyStates(StatesGroup):
    waiting_for_proxy = State()


# ===== Main Bot Class =====
class AioTGBot:
    """Объединённый aiogram бот для управления StarVellBot"""

    def __init__(self, token: str, admin_id: int, cardinal):
        self.token = token
        self.admin_id = admin_id
        self.cardinal = cardinal

        # Активация по паролю
        self.activation_password: Optional[str] = None
        self._load_activation_password()

        # Инициализация бота и диспетчера
        self.bot = Bot(token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
        self.storage = MemoryStorage()
        self.dp = Dispatcher(storage=self.storage)
        self.router = Router()

        # Настройки уведомлений: {chat_id: {notification_type: bool}}
        self.notification_settings: Dict[str, Dict[str, bool]] = (
            utils.load_notification_settings() or {}
        )

        # Фоновая задача форвардера сообщений
        self._forwarder_task: Optional[asyncio.Task] = None

        # Для отслеживания уже показанных сообщений
        self._seen_msg_ids: set[str] = set()

        # Регистрируем все обработчики
        self._register_all_handlers()
        self.dp.include_router(self.router)

    # ============================================================
    # АКТИВАЦИЯ И КОНФИГ
    # ============================================================

    def _load_activation_password(self) -> None:
        """Читает activation_password из configs/_main.cfg (или config/_main.cfg)."""
        cfg = configparser.ConfigParser()
        path_used = None

        try:
            if os.path.exists(CONFIG_PATH):
                cfg.read(CONFIG_PATH, encoding="utf-8")
                path_used = CONFIG_PATH
            elif os.path.exists(ALT_CONFIG_PATH):
                cfg.read(ALT_CONFIG_PATH, encoding="utf-8")
                path_used = ALT_CONFIG_PATH

            if path_used and cfg.has_section("Telegram"):
                self.activation_password = (
                    cfg.get("Telegram", "activation_password", fallback="").strip()
                ) or None
            else:
                self.activation_password = None

            if self.activation_password:
                logger.info("activation_password loaded: set")
            else:
                logger.info("activation_password loaded: empty")
        except Exception as e:
            logger.warning(f"Failed to load activation_password from config: {e}")
            self.activation_password = None

    def get_admin_id_from_config(self) -> int:
        """
        Возвращает актуальный admin_id из configs/_main.cfg.
        Если не удаётся прочитать — падает обратно на self.admin_id.
        """
        admin_id = 0
        cfg = configparser.ConfigParser()
        path_used = None

        try:
            if os.path.exists(CONFIG_PATH):
                cfg.read(CONFIG_PATH, encoding="utf-8")
                path_used = CONFIG_PATH
            elif os.path.exists(ALT_CONFIG_PATH):
                cfg.read(ALT_CONFIG_PATH, encoding="utf-8")
                path_used = ALT_CONFIG_PATH

            if path_used and cfg.has_section("Telegram"):
                admin_id = cfg.getint("Telegram", "admin_id", fallback=0)
        except Exception as e:
            logger.warning(f"Не удалось прочитать admin_id из конфига: {e}")

        if not admin_id:
            admin_id = int(self.admin_id or 0)

        return admin_id

    def update_admin_id_in_config(self, new_admin_id: int) -> None:
        """Записывает admin_id в configs/_main.cfg."""
        cfg = configparser.ConfigParser()
        path = (
            CONFIG_PATH
            if os.path.exists(CONFIG_PATH) or not os.path.exists(ALT_CONFIG_PATH)
            else ALT_CONFIG_PATH
        )

        try:
            if os.path.exists(path):
                cfg.read(path, encoding="utf-8")

            if not cfg.has_section("Telegram"):
                cfg.add_section("Telegram")

            cfg.set("Telegram", "admin_id", str(new_admin_id))

            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                cfg.write(f)

            logger.info("Activation: user %s set as admin_id in %s", new_admin_id, path)
        except Exception as e:
            logger.error(f"Не удалось обновить admin_id в конфиге {path}: {e}")

    def _is_admin(self, user_id: int) -> bool:
        """Проверка, является ли пользователь текущим админом."""
        current_admin = self.get_admin_id_from_config()
        return current_admin != 0 and user_id == current_admin
    def is_admin(self, user_id: int) -> bool:
        """
        Публичная обёртка вокруг _is_admin, чтобы можно было вызывать self.is_admin(...)
        в хендлерах.
        """
        return self._is_admin(user_id)

    # ============================================================
    # KEYBOARD BUILDERS
    # ============================================================

    def kb_main(self):
        """Главное меню (страница 1)"""
        kb = InlineKeyboardBuilder()
        kb.button(text="🔔 Уведомления", callback_data=f"{CBT.CATEGORY}:tg")
        kb.button(text="⚙️ Основные", callback_data=f"{CBT.CATEGORY}:main")
        kb.button(text="🌐 Язык", callback_data=f"{CBT.CATEGORY}:lang")
        kb.button(text="📁 Файлы", callback_data=f"{CBT.CATEGORY}:files")
        kb.button(text="📝 Шаблоны", callback_data=f"{CBT.CATEGORY}:ar")
        kb.button(text="🤖 Команды", callback_data=f"{CBT.CMD_LIST}:0")
        kb.button(text="➡️ Далее", callback_data=CBT.MAIN2)
        kb.adjust(1)
        return kb.as_markup()

    def kb_main2(self):
        """Главное меню (страница 2)"""
        kb = InlineKeyboardBuilder()
        kb.button(text="🙋 Приветствие", callback_data=f"{CBT.CATEGORY}:gr")
        kb.button(text="✅ Подтверждение заказа", callback_data=f"{CBT.CATEGORY}:oc")
        kb.button(text="⭐ Ответ на отзыв", callback_data=f"{CBT.CATEGORY}:rr")
        kb.button(text="👁️ Вид нового сообщения", callback_data=f"{CBT.CATEGORY}:mv")
        kb.button(text="🚫 Чёрный список", callback_data=f"{CBT.CATEGORY}:bl")
        kb.button(text="👥 Пользователи", callback_data=f"{CBT.AUTHORIZED_USERS}:0")
        kb.button(text="🌐 Прокси", callback_data=f"{CBT.PROXY}:0")
        kb.button(text="◀️ Назад", callback_data=CBT.MAIN)
        kb.adjust(1)
        return kb.as_markup()

    def kb_notifications(self, chat_id: int):
        """Клавиатура управления уведомлениями"""
        kb = InlineKeyboardBuilder()

        def status_icon(ntype: str) -> str:
            return "🟢" if self.is_notification_enabled(chat_id, ntype) else "🔴"

        kb.button(
            text=f"Новые сообщения {status_icon(utils.NotificationTypes.new_message)}",
            callback_data=f"{CBT.SWITCH_TG_NOTIFICATIONS}:{chat_id}:{utils.NotificationTypes.new_message}",
        )
        kb.button(
            text=f"Новые заказы {status_icon(utils.NotificationTypes.new_order)}",
            callback_data=f"{CBT.SWITCH_TG_NOTIFICATIONS}:{chat_id}:{utils.NotificationTypes.new_order}",
        )
        kb.button(text="◀️ Назад", callback_data=CBT.MAIN)
        kb.adjust(1)
        return kb.as_markup()

    def kb_main_settings(self):
        """Основные настройки"""
        kb = InlineKeyboardBuilder()

        def status_icon(value: bool) -> str:
            return "🟢" if value else "🔴"

        kb.button(
            text=f"Автоответчик {status_icon(self.get_main_flag('AutoResponse'))}",
            callback_data=f"{CBT.SWITCH}:Main:AutoResponse",
        )
        kb.button(
            text=f"Автовыдача {status_icon(self.get_main_flag('AutoDelivery'))}",
            callback_data=f"{CBT.SWITCH}:Main:AutoDelivery",
        )
        kb.button(
            text=f"Автоподнятие {status_icon(self.get_main_flag('AutoRaise'))}",
            callback_data=f"{CBT.SWITCH}:Main:AutoRaise",
        )
        kb.button(
            text=f"Автовосстановление {status_icon(self.get_main_flag('AutoRestore'))}",
            callback_data=f"{CBT.SWITCH}:Main:AutoRestore",
        )
        kb.button(text="◀️ Назад", callback_data=CBT.MAIN)
        kb.adjust(1)
        return kb.as_markup()

    def kb_blacklist_settings(self):
        """Настройки чёрного списка"""
        blacklist = self.cardinal.blacklist
        blacklist_text = ", ".join(
            f"<code>{utils.escape(user)}</code>"
            for user in sorted(blacklist, key=lambda x: x.lower())
        )

        if not blacklist_text:
            blacklist_text = "Список пуст"

        kb = InlineKeyboardBuilder()
        kb.button(text="➕ Добавить пользователя", callback_data=CBT.BAN)
        kb.button(text="➖ Удалить пользователя", callback_data=CBT.UNBAN)
        if blacklist:
            kb.button(text="🗑️ Очистить список", callback_data="clear_blacklist")
        kb.button(text="◀️ Назад", callback_data=CBT.MAIN2)
        kb.adjust(1)
        return kb.as_markup()

    def kb_templates_list(self, offset: int):
        """Список шаблонов ответов"""
        templates = utils.load_answer_templates()
        kb = InlineKeyboardBuilder()

        start_idx = offset
        end_idx = min(offset + 5, len(templates))

        for i in range(start_idx, end_idx):
            preview = templates[i][:30] + "..." if len(templates[i]) > 30 else templates[i]
            kb.button(text=f"📝 {preview}", callback_data=f"{CBT.EDIT_TMPLT}:{i}:{offset}")

        # Навигация
        if len(templates) > 5:
            nav_buttons = []
            if offset > 0:
                nav_buttons.append(("◀️", f"{CBT.TMPLT_LIST}:{max(0, offset-5)}"))
            if offset + 5 < len(templates):
                nav_buttons.append(("▶️", f"{CBT.TMPLT_LIST}:{offset+5}"))
            if nav_buttons:
                for text, callback in nav_buttons:
                    kb.button(text=text, callback_data=callback)

        kb.button(text="➕ Добавить", callback_data=f"{CBT.ADD_TMPLT}:{offset}")
        kb.button(text="◀️ Назад", callback_data=CBT.MAIN)
        kb.adjust(1)
        return kb.as_markup()

    def kb_edit_template(self, index: int, offset: int):
        """Редактирование шаблона"""
        kb = InlineKeyboardBuilder()
        kb.button(text="📝 Изменить", callback_data=f"{CBT.EDIT_TMPLT}:{index}:{offset}")
        kb.button(text="❌ Удалить", callback_data=f"{CBT.DEL_TMPLT}:{index}:{offset}")
        kb.button(text="◀️ Назад", callback_data=f"{CBT.TMPLT_LIST}:{offset}")
        kb.adjust(1)
        return kb.as_markup()

    def kb_cmd_list(self, offset: int):
        """Список команд автоответчика"""
        data = self.ar_load()
        keys = sorted(list(data.keys()), key=lambda s: s.lower())
        kb = InlineKeyboardBuilder()

        start_idx = offset
        end_idx = min(offset + 5, len(keys))

        for i in range(start_idx, end_idx):
            cmd = keys[i]
            kb.button(text=f"/{cmd}", callback_data=f"{CBT.EDIT_CMD}:{i}:{offset}")

        # Навигация
        if len(keys) > 5:
            nav_buttons = []
            if offset > 0:
                nav_buttons.append(("◀️", f"{CBT.CMD_LIST}:{max(0, offset-5)}"))
            if offset + 5 < len(keys):
                nav_buttons.append(("▶️", f"{CBT.CMD_LIST}:{offset+5}"))
            if nav_buttons:
                for text, callback in nav_buttons:
                    kb.button(text=text, callback_data=callback)

        kb.button(text="➕ Добавить", callback_data=f"{CBT.ADD_CMD}:{offset}")
        kb.button(text="◀️ Назад", callback_data=CBT.MAIN)
        kb.adjust(1)
        return kb.as_markup()

    def kb_edit_cmd(self, real_index: int, offset: int):
        """Редактирование команды"""
        kb = InlineKeyboardBuilder()
        kb.button(
            text="📝 Изменить ответ",
            callback_data=f"{CBT.EDIT_CMD_RESPONSE_TEXT}:{real_index}:{offset}",
        )
        kb.button(
            text="🔔 Текст уведомления",
            callback_data=f"{CBT.EDIT_CMD_NOTIFICATION_TEXT}:{real_index}:{offset}",
        )
        kb.button(
            text="🔔 Вкл/Выкл уведомления",
            callback_data=f"{CBT.SWITCH_CMD_NOTIFICATION}:{real_index}:{offset}",
        )
        kb.button(text="❌ Удалить", callback_data=f"{CBT.DEL_CMD}:{real_index}:{offset}")
        kb.button(text="◀️ Назад", callback_data=f"{CBT.CMD_LIST}:{offset}")
        kb.adjust(1)
        return kb.as_markup()

    def kb_proxy(self, offset: int = 0):
        """Настройки прокси"""
        s = self.load_settings()
        proxy_str = (s.get("Proxy", {}).get("value") or "").strip()
        enabled = bool(s.get("Proxy", {}).get("enabled", False))

        kb = InlineKeyboardBuilder()
        status = "🟢" if enabled else "🔴"
        kb.button(text=f"Состояние: {status}", callback_data=CBT.EMPTY)

        if proxy_str:
            kb.button(text=f"✅ {proxy_str}", callback_data=CBT.EMPTY)
            kb.button(
                text="🗑️ Удалить", callback_data=f"{CBT.DELETE_PROXY}:{offset}:0"
            )
        else:
            kb.button(text="— прокси не задан —", callback_data=CBT.EMPTY)

        kb.button(text="➕ Добавить", callback_data=f"{CBT.ADD_PROXY}:{offset}")
        kb.button(text="◀️ Назад", callback_data=CBT.MAIN2)
        kb.adjust(1)
        return kb.as_markup()

    def kb_authorized_users(self, offset: int):
        """Список авторизованных пользователей"""
        users = list(utils.load_authorized_users().keys())
        kb = InlineKeyboardBuilder()

        page = users[offset : offset + 8]
        for uid in page:
            kb.button(
                text=str(uid),
                callback_data=f"{CBT.AUTHORIZED_USER_SETTINGS}:{uid}:{offset}",
            )

        # Навигация
        if len(users) > 8:
            nav_buttons = []
            if offset > 0:
                nav_buttons.append(("◀️", f"{CBT.AUTHORIZED_USERS}:{max(0, offset-8)}"))
            if offset + 8 < len(users):
                nav_buttons.append(("▶️", f"{CBT.AUTHORIZED_USERS}:{offset+8}"))
            if nav_buttons:
                for text, callback in nav_buttons:
                    kb.button(text=text, callback_data=callback)

        kb.button(text="◀️ Назад", callback_data=CBT.MAIN)
        kb.adjust(2)
        return kb.as_markup()

    def kb_authorized_user_settings(self, user_id: int, offset: int):
        """Настройки пользователя"""
        kb = InlineKeyboardBuilder()
        kb.button(text="👤 Профиль", url=f"tg://user?id={user_id}")
        kb.button(text="❌ Удалить", callback_data=f"delete_user:{user_id}:{offset}")
        kb.button(text="◀️ Назад", callback_data=f"{CBT.AUTHORIZED_USERS}:{offset}")
        kb.adjust(1)
        return kb.as_markup()

    def kb_files_loader(self):
        """Загрузчик конфигов"""
        kb = InlineKeyboardBuilder()
        kb.button(text="📥 _main.cfg", callback_data=f"{CBT.DOWNLOAD_CFG}:main")
        kb.button(
            text="📥 auto_response.cfg",
            callback_data=f"{CBT.DOWNLOAD_CFG}:autoResponse",
        )
        kb.button(
            text="📥 auto_delivery.cfg",
            callback_data=f"{CBT.DOWNLOAD_CFG}:autoDelivery",
        )
        kb.button(text="◀️ Назад", callback_data=CBT.MAIN)
        kb.adjust(1)
        return kb.as_markup()

    def kb_lang(self):
        """Выбор языка"""
        kb = InlineKeyboardBuilder()
        for code, flag in (("ru", "🇷🇺"), ("en", "🇺🇸"), ("uk", "🇺🇦")):
            kb.button(text=flag, callback_data=f"{CBT.LANG}:{code}")
        kb.button(text="◀️ Назад", callback_data=CBT.MAIN)
        kb.adjust(3)
        return kb.as_markup()

    # ============================================================
    # SETTINGS HELPERS
    # ============================================================

    def _settings_path(self) -> str:
        """Путь к файлу настроек"""
        os.makedirs("storage", exist_ok=True)
        return os.path.join("storage", "settings.json")

    def load_settings(self) -> Dict:
        """Загрузка настроек"""
        try:
            p = self._settings_path()
            if not os.path.exists(p):
                return {}
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f) or {}
        except Exception:
            return {}

    def save_settings(self, settings: Dict) -> None:
        """Сохранение настроек"""
        try:
            with open(self._settings_path(), "w", encoding="utf-8") as f:
                json.dump(settings, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.warning(f"save_settings error: {e}")

    def get_main_flag(self, key: str, default: bool = False) -> bool:
        """Получение флага из настроек"""
        s = self.load_settings()
        return bool(s.get("Main", {}).get(key, default))

    def set_main_flag(self, key: str, value: bool) -> None:
        """Установка флага в настройках"""
        s = self.load_settings()
        s.setdefault("Main", {})
        s["Main"][key] = bool(value)
        self.save_settings(s)

    # ============================================================
    # AUTO-RESPONSE (COMMANDS) STORAGE
    # ============================================================

    def _ar_path(self) -> str:
        """Путь к файлу команд автоответчика"""
        os.makedirs("storage", exist_ok=True)
        return os.path.join("storage", "auto_response.json")

    def ar_load(self) -> Dict[str, Dict[str, str | int]]:
        """Загрузка команд автоответчика"""
        try:
            p = self._ar_path()
            if not os.path.exists(p):
                return {}
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f) or {}
        except Exception:
            return {}

    def ar_save(self, data: Dict[str, Dict[str, str | int]]):
        """Сохранение команд автоответчика"""
        with open(self._ar_path(), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    # ============================================================
    # NOTIFICATIONS
    # ============================================================

    def is_notification_enabled(self, chat_id: int | str, ntype: str) -> bool:
        """Проверка, включен ли тип уведомлений"""
        if ntype in (
            utils.NotificationTypes.critical,
            utils.NotificationTypes.important_announcement,
        ):
            return True
        chat_key = str(chat_id)
        return self.notification_settings.get(chat_key, {}).get(ntype, True)

    def toggle_notification(self, chat_id: int, ntype: str) -> bool:
        """Переключение типа уведомлений"""
        if ntype in (
            utils.NotificationTypes.critical,
            utils.NotificationTypes.important_announcement,
        ):
            return True
        chat_key = str(chat_id)
        self.notification_settings.setdefault(chat_key, {})
        curr = self.notification_settings[chat_key].get(ntype, True)
        new_val = not curr
        self.notification_settings[chat_key][ntype] = new_val
        try:
            utils.save_notification_settings(self.notification_settings)
        except Exception as e:
            logger.warning(f"save_notification_settings error: {e}")
        return new_val

    # ============================================================
    # HANDLERS REGISTRATION
    # ============================================================

    def _register_all_handlers(self):
        """Регистрация всех обработчиков"""

        # ===== АКТИВАЦИЯ ПО ПАРОЛЮ (ТОЧЕЧНО, НЕ ПЕРЕХВАТЫВАЕТ ВСЁ) =====
        password = self.activation_password

        if password:
            @self.router.message(F.text == password)
            async def activation_handler(message: Message):
                """
                Если admin_id ещё не задан и текст == activation_password,
                то назначаем отправителя админом и записываем в _main.cfg.
                """
                current_admin = self.get_admin_id_from_config()
                if current_admin:
                    return

                new_admin_id = message.from_user.id
                self.update_admin_id_in_config(new_admin_id)
                self.admin_id = new_admin_id

                await message.answer(
                    "✅ Пароль активации верный.\n"
                    "Вы назначены администратором бота.\n\n"
                    "♻️ Теперь отправьте <b>/reload</b>, чтобы перезапустить бота с новыми правами."
                )

        # ===== Команды =====

        @self.router.message(Command("start"))
        async def start_cmd(message: Message):
            current_admin = self.get_admin_id_from_config()

            # Бот ещё не активирован
            if current_admin == 0:
                if self.activation_password:
                    await message.answer(
                        "🔐 Бот ещё не активирован.\n\n"
                        "Отправьте <b>пароль активации</b> одним сообщением в этот чат, "
                        "чтобы стать администратором."
                    )
                else:
                    await message.answer(
                        "🔐 Бот ещё не активирован.\n"
                        "И не задан activation_password в configs/_main.cfg."
                    )
                return

            # Не админ
            if message.from_user.id != current_admin:
                await message.answer("❌ У вас нет доступа к этому боту.")
                return

            # Обновляем self.admin_id, чтобы остальные проверки работали
            self.admin_id = current_admin

            await message.answer(
                "⚙️ <b>Главное меню StarVellBot</b>\n\nВыберите раздел:",
                reply_markup=self.kb_main(),
            )

        @self.router.message(Command("status"))
        async def status_cmd(message: Message):
            if not self._is_admin(message.from_user.id):
                await message.answer("❌ У вас нет доступа к этой команде.")
                return

            stats = self.cardinal.get_stats()
            status_text = f"""
🤖 <b>Статус StarVellBot</b>

📊 <b>Статистика:</b>
• Заказов обработано: {stats['orders_processed']}
• Сообщений отправлено: {stats['messages_sent']}
• Время работы: {stats['uptime_formatted']}

🔧 <b>Состояние:</b>
• Бот: {'🟢 Работает' if self.cardinal.running else '🔴 Остановлен'}
• Аккаунт: {'🟢 Подключен' if self.cardinal.account and self.cardinal.account.is_initiated else '🔴 Отключен'}
• Плагинов: {len(self.cardinal.plugins)}
            """
            await message.answer(status_text)

        @self.router.message(Command("orders"))
        async def orders_cmd(message: Message):
            if not self._is_admin(message.from_user.id):
                await message.answer("❌ У вас нет доступа к этой команде.")
                return

            try:
                acc = self.cardinal.account
                if not acc or not hasattr(acc, "get_sorted_orders"):
                    await message.answer("❌ Аккаунт не инициализирован или метод недоступен.")
                    return

                # Пробуем разные способы получения заказов
                orders = []
                if hasattr(acc, "get_sorted_orders"):
                    orders = acc.get_sorted_orders()[:5]
                elif hasattr(acc, "orders"):
                    orders = (
                        list(acc.orders.values())[:5]
                        if isinstance(acc.orders, dict)
                        else acc.orders[:5]
                    )

                if not orders:
                    await message.answer("📋 Заказы не найдены.")
                    return

                orders_text = "📋 <b>Последние заказы:</b>\n\n"
                for order in orders:
                    order_id = getattr(order, "id", getattr(order, "order_id", "N/A"))
                    desc = getattr(order, "description", getattr(order, "desc", "Нет описания"))
                    price = getattr(order, "price", 0)
                    buyer = getattr(
                        order, "buyer_username", getattr(order, "buyer", "Unknown")
                    )
                    status = getattr(order, "status", "N/A")

                    orders_text += f"#{order_id} - {desc}\n"
                    orders_text += f"💰 {price}\n"
                    orders_text += f"👤 {buyer}\n"
                    orders_text += f"📊 {status}\n\n"

                await message.answer(orders_text)
            except Exception as e:
                logger.error(f"orders_cmd error: {e}")
                await message.answer(f"❌ Ошибка получения заказов: {e}")

        @self.router.message(Command("chats"))
        async def chats_cmd(message: Message):
            if not self._is_admin(message.from_user.id):
                await message.answer("❌ У вас нет доступа к этой команде.")
                return

            try:
                acc = self.cardinal.account
                if not acc:
                    await message.answer("❌ Аккаунт не инициализирован.")
                    return

                # Безопасное получение профиля
                prof = {}
                if hasattr(acc, "get_profile"):
                    prof = acc.get_profile() or {}
                elif hasattr(acc, "profile"):
                    prof = acc.profile or {}

                unread = prof.get("unreadChatIds") or prof.get("unread_chat_ids") or []

                # Безопасное получение сообщений
                new_msgs = []
                if hasattr(acc, "get_new_messages"):
                    new_msgs = (acc.get_new_messages() or [])[:5]
                elif hasattr(acc, "messages"):
                    new_msgs = (
                        list(acc.messages.values())[:5]
                        if isinstance(acc.messages, dict)
                        else (acc.messages or [])[:5]
                    )

                lines = [f"💬 Всего непрочитанных чатов: <b>{len(unread)}</b>"]
                if new_msgs:
                    lines.append("\n🆕 <b>Последние сообщения:</b>")
                    for m in new_msgs:
                        preview = (m.get("content") or m.get("text") or "")
                        if len(preview) > 60:
                            preview = preview[:60] + "..."
                        author = m.get("author") or m.get("from") or "?"
                        lines.append(
                            f"• <b>{utils.escape(author)}</b>: "
                            f"<code>{utils.escape(preview)}</code>"
                        )

                await message.answer("\n".join(lines))
            except Exception as e:
                logger.error(f"chats_cmd error: {e}")
                await message.answer(f"❌ Ошибка получения чатов: {e}")

        @self.router.message(Command("plugins"))
        async def plugins_cmd(message: Message):
            """
            Показывает список загруженных плагинов из PluginManager.
            """
            if not self.is_admin(message.from_user.id):
                await message.answer("❌ У вас нет доступа к этой команде.")
                return

            # Сначала пытаемся взять из PluginManager
            plugins: Dict[str, object] = {}
            pm = getattr(self.cardinal, "plugin_manager", None)
            if pm is not None and hasattr(pm, "plugins"):
                plugins = getattr(pm, "plugins", {}) or {}
            else:
                # Фоллбек: старый вариант через cardinal.plugins
                plugins = getattr(self.cardinal, "plugins", {}) or {}

            if not plugins:
                await message.answer("🔌 Плагины не загружены (список пуст).")
                return

            plugins_text = "🔌 <b>Плагины:</b>\n\n"
            for name, plugin in plugins.items():
                status = "🟢" if getattr(plugin, "enabled", True) else "🔴"
                version = getattr(plugin, "version", "Unknown")
                plugins_text += f"{status} <b>{name}</b> v{version}\n"

            await message.answer(plugins_text)
        @self.router.message(Command("blacklist", "bl"))
        async def blacklist_cmd(message: Message):
            if not self._is_admin(message.from_user.id):
                await message.answer("❌ У вас нет доступа к этой команде.")
                return

            blacklist = self.cardinal.blacklist
            if not blacklist:
                await message.answer("📝 Черный список пуст")
                return

            blacklist_text = ", ".join(
                f"<code>{utils.escape(user)}</code>"
                for user in sorted(blacklist, key=lambda x: x.lower())
            )

            chunks = utils.split_by_limit([blacklist_text], 4096)
            for chunk in chunks:
                await message.answer(
                    f"<b>🚫 Черный список ({len(blacklist)} пользователей):</b>\n\n{chunk[0]}"
                )

        # ===== /reload — ПОЛНЫЙ РЕСТАРТ ПРОЦЕССА =====
        @self.router.message(Command("reload"))
        async def reload_cmd(message: Message):
            """
            Полный перезапуск процесса:
            - перечитывается _main.cfg
            - заново инициализируется Cardinal
            - перезапускается aiogram-бот
            - плагины грузятся с диска по-новой
            """
            current_admin = self.get_admin_id_from_config()
            if message.from_user.id != current_admin or current_admin == 0:
                await message.answer("❌ У вас нет доступа к этой команде.")
                return

            await message.answer("♻️ Перезапуск бота и ядра...")

            # Попробуем мягко остановить ядро
            try:
                if self.cardinal and hasattr(self.cardinal, "stop"):
                    self.cardinal.stop()
            except Exception as e:
                logger.warning(f"Ошибка при остановке Cardinal перед перезапуском: {e}")

            # Планируем перезапуск процесса
            loop = asyncio.get_running_loop()

            def _do_restart():
                try:
                    logger.warning("♻️ Выполняю os.execv для перезапуска процесса...")
                    os.execv(sys.executable, [sys.executable] + sys.argv)
                except Exception as e:
                    logger.critical(f"Не удалось перезапустить процесс: {e}", exc_info=True)

            loop.call_later(0.5, _do_restart)

        # ===== Главное меню =====
        @self.router.callback_query(F.data == CBT.MAIN)
        async def main_menu(callback: CallbackQuery):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return

            await safe_edit_message(
                callback,
                "⚙️ <b>Главное меню StarVellBot</b>\n\nВыберите раздел:",
                reply_markup=self.kb_main(),
            )
            await callback.answer()

        @self.router.callback_query(F.data == CBT.MAIN2)
        async def main_menu2(callback: CallbackQuery):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return

            await safe_edit_message(
                callback,
                "⚙️ <b>Главное меню StarVellBot</b>\n\nСтраница 2:",
                reply_markup=self.kb_main2(),
            )
            await callback.answer()

        # ===== Категории =====
        @self.router.callback_query(F.data.startswith(f"{CBT.CATEGORY}:"))
        async def open_category(callback: CallbackQuery):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return

            cat = callback.data.split(":", 1)[1]

            if cat == "tg":
                try:
                    await safe_edit_message(
                        callback,
                        "🔔 <b>Настройки уведомлений</b>",
                        reply_markup=self.kb_notifications(callback.message.chat.id),
                    )
                except aiogram.exceptions.TelegramBadRequest as e:
                    if "message is not modified" not in str(e):
                        raise
            elif cat == "main":
                await safe_edit_message(
                    callback,
                    "⚙️ <b>Основные настройки</b>",
                    reply_markup=self.kb_main_settings(),
                )
            elif cat == "ar":
                await safe_edit_message(
                    callback,
                    "📝 <b>Шаблоны ответов</b>",
                    reply_markup=self.kb_templates_list(0),
                )
            elif cat == "files":
                await safe_edit_message(
                    callback,
                    "📁 <b>Управление файлами</b>",
                    reply_markup=self.kb_files_loader(),
                )
            elif cat == "lang":
                await safe_edit_message(
                    callback,
                    "🌐 <b>Настройки языка</b>",
                    reply_markup=self.kb_lang(),
                )
            elif cat == "bl":
                blacklist = self.cardinal.blacklist
                blacklist_text = ", ".join(
                    f"<code>{utils.escape(user)}</code>"
                    for user in sorted(blacklist, key=lambda x: x.lower())
                )
                if not blacklist_text:
                    blacklist_text = "Список пуст"

                text = f"""<b>🚫 Черный список</b>

<b>Пользователи в ЧС:</b>
{blacklist_text}

<i>Всего пользователей: {len(blacklist)}</i>"""

                await safe_edit_message(
                    callback, text, reply_markup=self.kb_blacklist_settings()
                )
            else:
                await callback.message.edit_text(
                    "⚙️ Раздел в разработке", reply_markup=self.kb_main2()
                )

            await callback.answer()

        # ===== Уведомления =====
        @self.router.callback_query(
            F.data.startswith(f"{CBT.SWITCH_TG_NOTIFICATIONS}:")
        )
        async def switch_notification(callback: CallbackQuery):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return

            try:
                _, chat_id_str, ntype = callback.data.split(":")
                self.toggle_notification(int(chat_id_str), ntype)
                await safe_edit_message(
                    callback,
                    "🔔 <b>Настройки уведомлений</b>",
                    reply_markup=self.kb_notifications(callback.message.chat.id),
                )
                await callback.answer("✅ Переключено")
            except Exception as e:
                logger.error(f"switch_notification error: {e}")
                await callback.answer("❌ Ошибка", show_alert=True)

        # ===== Основные настройки =====
        @self.router.callback_query(F.data.startswith(f"{CBT.SWITCH}:"))
        async def switch_main_setting(callback: CallbackQuery):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return

            try:
                _, section, key = callback.data.split(":")
                if section != "Main":
                    await callback.answer("⚙️ В разработке")
                    return

                current = self.get_main_flag(key, False)
                self.set_main_flag(key, not current)

                await callback.message.edit_text(
                    "⚙️ <b>Основные настройки</b>",
                    reply_markup=self.kb_main_settings(),
                )
                await callback.answer("✅ Переключено")
            except Exception as e:
                logger.error(f"switch_main_setting error: {e}")
                await callback.answer("❌ Ошибка", show_alert=True)

        # ===== Чёрный список =====
        @self.router.callback_query(F.data == CBT.BAN)
        async def act_ban_user(callback: CallbackQuery, state: FSMContext):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return

            await callback.message.answer(
                "🚫 <b>Добавление в черный список</b>\n\nВведите никнейм пользователя:"
            )
            await state.set_state(BlacklistStates.waiting_for_ban)
            await callback.answer()

        @self.router.message(BlacklistStates.waiting_for_ban)
        async def ban_user(message: Message, state: FSMContext):
            if not self._is_admin(message.from_user.id):
                await state.clear()
                return

            await state.clear()

            nickname = message.text.strip()
            if not nickname:
                await message.reply("❌ Никнейм не может быть пустым")
                return

            if nickname in self.cardinal.blacklist:
                await message.reply(
                    f"❌ Пользователь <code>{utils.escape(nickname)}</code> уже в черном списке"
                )
                return

            self.cardinal.blacklist.append(nickname)
            self.cardinal.save_blacklist()

            logger.info(
                f"Пользователь {message.from_user.username} ({message.from_user.id}) "
                f"добавил в ЧС: {nickname}"
            )

            kb = InlineKeyboardBuilder()
            kb.button(text="◀️ Назад", callback_data=f"{CBT.CATEGORY}:bl")
            kb.button(text="➕ Еще", callback_data=CBT.BAN)
            kb.adjust(2)

            await message.reply(
                f"✅ Пользователь <code>{utils.escape(nickname)}</code> добавлен в черный список",
                reply_markup=kb.as_markup(),
            )

        @self.router.callback_query(F.data == CBT.UNBAN)
        async def act_unban_user(callback: CallbackQuery, state: FSMContext):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return

            await callback.message.answer(
                "✅ <b>Удаление из черного списка</b>\n\nВведите никнейм пользователя:"
            )
            await state.set_state(BlacklistStates.waiting_for_unban)
            await callback.answer()

        @self.router.message(BlacklistStates.waiting_for_unban)
        async def unban_user(message: Message, state: FSMContext):
            if not self._is_admin(message.from_user.id):
                await state.clear()
                return

            await state.clear()

            nickname = message.text.strip()
            if not nickname:
                await message.reply("❌ Никнейм не может быть пустым")
                return

            if nickname not in self.cardinal.blacklist:
                await message.reply(
                    f"❌ Пользователь <code>{utils.escape(nickname)}</code> не найден в черном списке"
                )
                return

            self.cardinal.blacklist.remove(nickname)
            self.cardinal.save_blacklist()

            logger.info(
                f"Пользователь {message.from_user.username} ({message.from_user.id}) "
                f"удалил из ЧС: {nickname}"
            )

            kb = InlineKeyboardBuilder()
            kb.button(text="◀️ Назад", callback_data=f"{CBT.CATEGORY}:bl")
            kb.button(text="➖ Еще", callback_data=CBT.UNBAN)
            kb.adjust(2)

            await message.reply(
                f"✅ Пользователь <code>{utils.escape(nickname)}</code> удален из черного списка",
                reply_markup=kb.as_markup(),
            )

        @self.router.callback_query(F.data == "clear_blacklist")
        async def clear_blacklist(callback: CallbackQuery):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return

            if not self.cardinal.blacklist:
                await callback.answer("❌ Черный список уже пуст", show_alert=True)
                return

            self.cardinal.blacklist.clear()
            self.cardinal.save_blacklist()

            logger.info(
                f"Пользователь {callback.from_user.username} ({callback.from_user.id}) "
                f"очистил черный список"
            )

            await safe_edit_message(callback, "✅ Черный список очищен")
            await callback.answer()

        # ===== Шаблоны ответов =====
        @self.router.callback_query(F.data.startswith(f"{CBT.TMPLT_LIST}:"))
        async def templates_list(callback: CallbackQuery):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return

            _, offset_str = callback.data.split(":")
            offset = int(offset_str)
            await safe_edit_message(
                callback,
                "📝 <b>Шаблоны ответов</b>",
                reply_markup=self.kb_templates_list(offset),
            )
            await callback.answer()

        @self.router.callback_query(F.data.startswith(f"{CBT.ADD_TMPLT}:"))
        async def add_template_act(callback: CallbackQuery, state: FSMContext):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return

            _, offset_str = callback.data.split(":")
            await state.set_state(TemplateStates.waiting_for_template)
            await state.update_data(offset=int(offset_str))
            await callback.message.answer("📝 Отправьте текст нового шаблона")
            await callback.answer()

        @self.router.message(TemplateStates.waiting_for_template)
        async def add_template_msg(message: Message, state: FSMContext):
            if not self._is_admin(message.from_user.id):
                await state.clear()
                return

            data = await state.get_data()
            offset = data.get("offset", 0)
            await state.clear()

            templates = utils.load_answer_templates()
            templates.append(message.text or "")
            utils.save_answer_templates(templates)

            await message.answer(
                "✅ Шаблон добавлен",
                reply_markup=self.kb_templates_list(offset),
            )

        @self.router.callback_query(F.data.startswith(f"{CBT.DEL_TMPLT}:"))
        async def delete_template(callback: CallbackQuery):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return

            _, idx_str, offset_str = callback.data.split(":")
            idx = int(idx_str)
            offset = int(offset_str)

            templates = utils.load_answer_templates()
            if 0 <= idx < len(templates):
                templates.pop(idx)
                utils.save_answer_templates(templates)

            await callback.message.edit_text(
                "📝 <b>Шаблоны ответов</b>",
                reply_markup=self.kb_templates_list(offset),
            )
            await callback.answer("✅ Удалено")

        # ===== Команды автоответчика =====
        @self.router.callback_query(F.data.startswith(f"{CBT.CMD_LIST}:"))
        async def cmd_list(callback: CallbackQuery):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return

            _, offset_str = callback.data.split(":")
            offset = int(offset_str)
            await safe_edit_message(
                callback,
                "🤖 <b>Команды автоответчика</b>",
                reply_markup=self.kb_cmd_list(offset),
            )
            await callback.answer()

        @self.router.callback_query(F.data.startswith(f"{CBT.ADD_CMD}:"))
        async def add_cmd_act(callback: CallbackQuery, state: FSMContext):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return

            _, offset_str = callback.data.split(":")
            await state.set_state(CommandStates.waiting_for_command_name)
            await state.update_data(offset=int(offset_str))
            await callback.message.answer("➕ Отправьте название команды (без слеша)")
            await callback.answer()

        @self.router.message(CommandStates.waiting_for_command_name)
        async def add_cmd_name(message: Message, state: FSMContext):
            if not self._is_admin(message.from_user.id):
                await state.clear()
                return

            cmd_name = (message.text or "").strip().lstrip("/")
            if not cmd_name:
                await message.reply("❌ Команда не может быть пустой")
                return

            await state.update_data(cmd_name=cmd_name)
            await state.set_state(CommandStates.waiting_for_command_response)
            await message.answer("📝 Отправьте текст ответа для команды")

        @self.router.message(CommandStates.waiting_for_command_response)
        async def add_cmd_response(message: Message, state: FSMContext):
            if not self._is_admin(message.from_user.id):
                await state.clear()
                return

            data = await state.get_data()
            cmd_name = data.get("cmd_name")
            offset = data.get("offset", 0)
            await state.clear()

            ar_data = self.ar_load()
            ar_data[cmd_name] = {
                "response": message.text or "",
                "telegramNotification": 0,
                "notificationText": "",
            }
            self.ar_save(ar_data)

            await message.answer(
                "✅ Команда добавлена",
                reply_markup=self.kb_cmd_list(offset),
            )

        @self.router.callback_query(F.data.startswith(f"{CBT.EDIT_CMD}:"))
        async def edit_cmd(callback: CallbackQuery):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return

            _, real_index_str, offset_str = callback.data.split(":")
            real_index = int(real_index_str)
            offset = int(offset_str)
            await callback.message.edit_text(
                "⚙️ <b>Редактирование команды</b>",
                reply_markup=self.kb_edit_cmd(real_index, offset),
            )
            await callback.answer()

        @self.router.callback_query(F.data.startswith(f"{CBT.DEL_CMD}:"))
        async def delete_cmd(callback: CallbackQuery):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return

            _, real_index_str, offset_str = callback.data.split(":")
            real_index = int(real_index_str)
            offset = int(offset_str)

            ar_data = self.ar_load()
            keys = sorted(list(ar_data.keys()), key=lambda s: s.lower())
            if 0 <= real_index < len(keys):
                ar_data.pop(keys[real_index], None)
                self.ar_save(ar_data)

            await safe_edit_message(
                callback,
                "🤖 <b>Команды автоответчика</b>",
                reply_markup=self.kb_cmd_list(offset),
            )
            await callback.answer("✅ Удалено")

        @self.router.callback_query(
            F.data.startswith(f"{CBT.SWITCH_CMD_NOTIFICATION}:")
        )
        async def switch_cmd_notification(callback: CallbackQuery):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return

            _, real_index_str, offset_str = callback.data.split(":")
            real_index = int(real_index_str)
            offset = int(offset_str)

            ar_data = self.ar_load()
            keys = sorted(list(ar_data.keys()), key=lambda s: s.lower())
            if 0 <= real_index < len(keys):
                cmd = keys[real_index]
                flag = int(ar_data.get(cmd, {}).get("telegramNotification", 0))
                ar_data.setdefault(cmd, {})["telegramNotification"] = 0 if flag else 1
                self.ar_save(ar_data)

            await safe_edit_message(
                callback,
                "⚙️ <b>Редактирование команды</b>",
                reply_markup=self.kb_edit_cmd(real_index, offset),
            )
            await callback.answer("✅ Переключено")

        @self.router.callback_query(
            F.data.startswith(f"{CBT.EDIT_CMD_RESPONSE_TEXT}:")
        )
        async def edit_cmd_response_act(callback: CallbackQuery, state: FSMContext):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return

            _, real_index_str, offset_str = callback.data.split(":")
            await state.set_state(CommandStates.waiting_for_edit_response)
            await state.update_data(real_index=int(real_index_str), offset=int(offset_str))
            await callback.message.answer("📝 Отправьте новый текст ответа")
            await callback.answer()

        @self.router.message(CommandStates.waiting_for_edit_response)
        async def edit_cmd_response_msg(message: Message, state: FSMContext):
            if not self._is_admin(message.from_user.id):
                await state.clear()
                return

            data = await state.get_data()
            real_index = data.get("real_index")
            offset = data.get("offset", 0)
            await state.clear()

            ar_data = self.ar_load()
            keys = sorted(list(ar_data.keys()), key=lambda s: s.lower())
            if 0 <= real_index < len(keys):
                cmd = keys[real_index]
                ar_data.setdefault(cmd, {})["response"] = message.text or ""
                self.ar_save(ar_data)

            await message.answer(
                "✅ Ответ обновлен",
                reply_markup=self.kb_edit_cmd(real_index, offset),
            )

        @self.router.callback_query(
            F.data.startswith(f"{CBT.EDIT_CMD_NOTIFICATION_TEXT}:")
        )
        async def edit_cmd_notif_act(callback: CallbackQuery, state: FSMContext):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return

            _, real_index_str, offset_str = callback.data.split(":")
            await state.set_state(CommandStates.waiting_for_edit_notification)
            await state.update_data(real_index=int(real_index_str), offset=int(offset_str))
            await callback.message.answer("🔔 Отправьте новый текст уведомления")
            await callback.answer()

        @self.router.message(CommandStates.waiting_for_edit_notification)
        async def edit_cmd_notif_msg(message: Message, state: FSMContext):
            if not self._is_admin(message.from_user.id):
                await state.clear()
                return

            data = await state.get_data()
            real_index = data.get("real_index")
            offset = data.get("offset", 0)
            await state.clear()

            ar_data = self.ar_load()
            keys = sorted(list(ar_data.keys()), key=lambda s: s.lower())
            if 0 <= real_index < len(keys):
                cmd = keys[real_index]
                ar_data.setdefault(cmd, {})["notificationText"] = message.text or ""
                self.ar_save(ar_data)

            await message.answer(
                "✅ Уведомление обновлено",
                reply_markup=self.kb_edit_cmd(real_index, offset),
            )

        # ===== Прокси =====
        @self.router.callback_query(F.data.startswith(f"{CBT.PROXY}:"))
        async def open_proxy(callback: CallbackQuery):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return

            _, offset_str = callback.data.split(":")
            offset = int(offset_str)
            await safe_edit_message(
                callback,
                "🌐 <b>Настройки прокси</b>",
                reply_markup=self.kb_proxy(offset),
            )
            await callback.answer()

        @self.router.callback_query(F.data.startswith(f"{CBT.ADD_PROXY}:"))
        async def add_proxy_act(callback: CallbackQuery, state: FSMContext):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return

            _, offset_str = callback.data.split(":")
            await state.set_state(ProxyStates.waiting_for_proxy)
            await state.update_data(offset=int(offset_str))
            await callback.message.answer(
                "🌐 Отправьте прокси в формате login:pass@ip:port или ip:port"
            )
            await callback.answer()

        @self.router.message(ProxyStates.waiting_for_proxy)
        async def add_proxy_msg(message: Message, state: FSMContext):
            if not self._is_admin(message.from_user.id):
                await state.clear()
                return

            data = await state.get_data()
            offset = data.get("offset", 0)
            await state.clear()

            proxy = (message.text or "").strip()
            s = self.load_settings()
            s.setdefault("Proxy", {})
            s["Proxy"]["value"] = proxy
            s["Proxy"].setdefault("enabled", True)
            self.save_settings(s)

            await message.answer(
                "✅ Прокси сохранён",
                reply_markup=self.kb_proxy(offset),
            )

        @self.router.callback_query(F.data.startswith(f"{CBT.DELETE_PROXY}:"))
        async def delete_proxy(callback: CallbackQuery):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return

            _, offset_str, _ = callback.data.split(":")
            offset = int(offset_str)

            s = self.load_settings()
            if s.get("Proxy"):
                s["Proxy"]["value"] = ""
                self.save_settings(s)

            await safe_edit_message(
                callback,
                "🌐 <b>Настройки прокси</b>",
                reply_markup=self.kb_proxy(offset),
            )
            await callback.answer("✅ Удалено")

        # ===== Авторизованные пользователи =====
        @self.router.callback_query(F.data.startswith(f"{CBT.AUTHORIZED_USERS}:"))
        async def open_auth_users(callback: CallbackQuery):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return

            _, offset_str = callback.data.split(":")
            offset = int(offset_str)
            await safe_edit_message(
                callback,
                "👥 <b>Авторизованные пользователи</b>",
                reply_markup=self.kb_authorized_users(offset),
            )
            await callback.answer()

        @self.router.callback_query(
            F.data.startswith(f"{CBT.AUTHORIZED_USER_SETTINGS}:")
        )
        async def open_auth_user_settings(callback: CallbackQuery):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return

            _, uid_str, offset_str = callback.data.split(":")
            uid = int(uid_str)
            offset = int(offset_str)
            await safe_edit_message(
                callback,
                f"👤 <b>Пользователь</b> <code>{uid}</code>",
                reply_markup=self.kb_authorized_user_settings(uid, offset),
            )
            await callback.answer()

        @self.router.callback_query(F.data.startswith("delete_user:"))
        async def delete_user(callback: CallbackQuery):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return

            _, uid_str, offset_str = callback.data.split(":")
            uid = int(uid_str)
            offset = int(offset_str)

            users = utils.load_authorized_users()
            if uid in users:
                users.pop(uid)
                utils.save_authorized_users(users)

            await safe_edit_message(
                callback,
                "👥 <b>Авторизованные пользователи</b>",
                reply_markup=self.kb_authorized_users(offset),
            )
            await callback.answer("✅ Удалено")

        # ===== Загрузка конфигов =====
        @self.router.callback_query(F.data.startswith(f"{CBT.DOWNLOAD_CFG}:"))
        async def download_config(callback: CallbackQuery):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return

            _, which = callback.data.split(":")

            mapping = {
                "main": ("configs/_main.cfg", "_main.cfg"),
                "autoResponse": ("configs/auto_response.cfg", "auto_response.cfg"),
                "autoDelivery": ("configs/auto_delivery.cfg", "auto_delivery.cfg"),
            }

            path, fname = mapping.get(which, (None, None))
            if not path or not os.path.exists(path):
                await callback.answer("❌ Файл не найден", show_alert=True)
                return

            from aiogram.types import FSInputFile

            file = FSInputFile(path)
            await self.bot.send_document(
                callback.message.chat.id, document=file, caption=fname
            )
            await callback.answer()

        # ===== Язык =====
        @self.router.callback_query(F.data.startswith(f"{CBT.LANG}:"))
        async def switch_language(callback: CallbackQuery):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return

            _, lang = callback.data.split(":")

            s = self.load_settings()
            s.setdefault("Other", {})
            s["Other"]["language"] = lang
            self.save_settings(s)

            await safe_edit_message(
                callback,
                "🌐 <b>Настройки языка</b>",
                reply_markup=self.kb_lang(),
            )
            await callback.answer("✅ Сохранено")

        # ===== Пустые callback'и =====
        @self.router.callback_query(F.data == CBT.EMPTY)
        async def empty_callback(callback: CallbackQuery):
            if not self._is_admin(callback.from_user.id):
                await callback.answer("❌ Нет доступа", show_alert=True)
                return
            await callback.answer()

    # ============================================================
    # BACKGROUND MESSAGE FORWARDER
    # ============================================================

    async def _forward_messages_loop(self):
        """Фоновая задача для пересылки новых сообщений"""
        while True:
            try:
                acc = getattr(self.cardinal, "account", None)
                if not acc or not getattr(acc, "is_initiated", False):
                    await asyncio.sleep(0.5)
                    continue

                if not self.is_notification_enabled(
                    self.admin_id, utils.NotificationTypes.new_message
                ):
                    await asyncio.sleep(0.5)
                    continue

                new_msgs = acc.get_new_messages() or []
                for m in new_msgs:
                    # Создаём уникальный ID сообщения
                    mid = str(
                        m.get("id")
                        or m.get("_id")
                        or f"{m.get('chatId') or m.get('chat_id')}:{m.get('created_at') or m.get('ts') or m.get('content')}"
                    )

                    if mid in self._seen_msg_ids:
                        continue

                    self._seen_msg_ids.add(mid)

                    # Ограничиваем размер set
                    if len(self._seen_msg_ids) > 5000:
                        self._seen_msg_ids = set(list(self._seen_msg_ids)[-3000:])

                    author = m.get("author") or m.get("from") or "user"
                    text = m.get("content") or m.get("text") or ""
                    chat_id = m.get("chatId") or m.get("chat_id") or ""
                    preview = text if len(text) <= 1000 else text[:997] + "..."
                    chat_link = f"https://starvell.com/chat/{chat_id}"

                    body = (
                        "💬 <b>Новое сообщение</b>\n\n"
                        f"👤 От: <b>{utils.escape(author)}</b>\n"
                        f"🔗 <a href=\"{chat_link}\">{chat_link}</a>\n\n"
                        f"{utils.escape(preview)}"
                    )

                    await self.bot.send_message(
                        self.admin_id,
                        body,
                        link_preview_options=LinkPreviewOptions(is_disabled=True),
                    )

                await asyncio.sleep(0.5)
            except Exception as e:
                logger.error(f"Message forwarder error: {e}")
                await asyncio.sleep(1.0)

    # ============================================================
    # NOTIFICATION METHODS
    # ============================================================

    async def send_notification(self, text: str) -> bool:
        """Отправляет уведомление администратору"""
        try:
            await self.bot.send_message(self.admin_id, text, parse_mode="HTML")
            logger.info(
                f"🔎 Отправка в Telegram: admin_id={self.admin_id}, текст={text[:40]}"
            )
            return True
        except Exception as e:
            logger.error(f"Send notification error: {e}")
            return False

    async def send_order_notification(self, order):
        """Отправляет уведомление о заказе"""
        if not self.is_notification_enabled(
            self.admin_id, utils.NotificationTypes.new_order
        ):
            return

        text = f"""
🆕 <b>Новый заказ!</b>

📋 #{order.id}
💰 {order.price} {order.currency.value}
👤 {order.buyer_username}
📝 {order.description}
        """
        await self.send_notification(text)

    async def send_message_notification(self, message_data):
        """Отправляет уведомление о сообщении"""
        if not self.is_notification_enabled(
            self.admin_id, utils.NotificationTypes.new_message
        ):
            return

        author = message_data.get("author", "Unknown")
        text = message_data.get("text", "")[:100]

        notification = f"""
💬 <b>Новое сообщение</b>

👤 От: {utils.escape(author)}
💬 {utils.escape(text)}{'...' if len(message_data.get('text', '')) > 100 else ''}
        """
        await self.send_notification(notification)

    # ============================================================
    # LIFECYCLE METHODS
    # ============================================================

    async def start(self):
        """Запускает бота"""
        try:
            logger.info("🚀 Запуск aiogram бота...")

            # Запускаем форвардер сообщений
            self._forwarder_task = asyncio.create_task(self._forward_messages_loop())

            # Запускаем polling
            await self.dp.start_polling(self.bot)

        except Exception as e:
            logger.error(f"Ошибка запуска бота: {e}")
            raise

    async def stop(self):
        """Останавливает бота"""
        try:
            logger.info("⏹️ Остановка aiogram бота...")

            # Останавливаем форвардер
            if self._forwarder_task:
                self._forwarder_task.cancel()
                try:
                    await self._forwarder_task
                except asyncio.CancelledError:
                    pass

            # Закрываем бота
            await self.bot.session.close()
            await self.dp.storage.close()

            logger.info("✅ Бот остановлен")
        except Exception as e:
            logger.error(f"Ошибка остановки бота: {e}")

    async def run(self):
        """Основной метод запуска (алиас для start)"""
        await self.start()
