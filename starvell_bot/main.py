import asyncio
import logging
import logging.config
import os
import sys
from contextlib import suppress

# ----------------- 1. Проверка зависимостей -----------------

REQUIRED_PACKAGES = ["lxml", "bcrypt", "colorama", "aiogram"]


def check_dependencies() -> None:
    """
    Лёгкая проверка обязательных библиотек.
    Если чего-то нет — сразу выходим, чтобы не ловить странные ошибки дальше.
    """
    try:
        from importlib import import_module  # noqa: F401
        from colorama import Fore, Style, init as colorama_init  # type: ignore

        colorama_init(autoreset=True)
    except Exception:
        # Даже без colorama продолжаем, просто без красивых цветов
        def _print_ok(name: str) -> None:
            print(f"[OK] {name} найден.")

        def _print_fail(name: str, exc: Exception) -> None:
            print(f"[FAIL] {name} не найден: {exc}")
            print(f"Установи пакет: pip install {name}")

        for pkg in REQUIRED_PACKAGES:
            try:
                __import__(pkg)
                _print_ok(pkg)
            except Exception as e:  # noqa: BLE001
                _print_fail(pkg, e)
                sys.exit(1)
        return

    from colorama import Fore, Style  # type: ignore

    for pkg in REQUIRED_PACKAGES:
        try:
            __import__(pkg)
            print(f"{Fore.GREEN}[OK]{Style.RESET_ALL} {pkg} найден.")
        except Exception as e:  # noqa: BLE001
            print(f"{Fore.RED}[FAIL]{Style.RESET_ALL} {pkg} не найден: {e}")
            print(f"{Fore.YELLOW}Установи пакет: pip install {pkg}{Style.RESET_ALL}")
            sys.exit(1)


check_dependencies()

# Теперь можно безопасно использовать colorama
from colorama import Fore, Style, init as colorama_init  # type: ignore

colorama_init(autoreset=True)

# ----------------- 2. ASCII-баннер -----------------

VERSION = "1.0.0 SV"

logo = r"""
+------------------------------------------------+
|                                                |
|                S T A R V E L L                 |
|                     B O T                      |
|                                                |
+------------------------------------------------+
                      [ fondav4ik × dadayahehe ]
"""

print(f"{Style.RESET_ALL}{Fore.CYAN}{logo}{Style.RESET_ALL}")
print(f"{Fore.RED}{Style.BRIGHT}v{VERSION}{Style.RESET_ALL}\n")

# ----------------- 3. Импорт проекта -----------------

import config_loader as cfg_loader  # type: ignore
from cardinal import Cardinal  # type: ignore
from first_setup import first_setup  # noqa: F401  # type: ignore
from tg_bot.aio_bot import AioTGBot  # type: ignore
from core.plugin_manager import PluginManager  # type: ignore
from StarVellAPI.api_create_lot import StarVellAPI  # type: ignore
from aiogram.types import BotCommand  # type: ignore

# Пытаемся подтянуть кастомный LOGGER_CONFIG (если есть)
try:
    from Utils.logger import LOGGER_CONFIG  # type: ignore
except Exception:  # noqa: BLE001
    LOGGER_CONFIG = None


if LOGGER_CONFIG:
    logging.config.dictConfig(LOGGER_CONFIG)
else:
    logging.basicConfig(
        level=logging.INFO,
        format="[%(asctime)s] %(levelname)s %(name)s: %(message)s",
    )

logging.raiseExceptions = False
logger = logging.getLogger("StarVell.Main")


# ----------------- 4. Функция запуска aiogram-бота -----------------


async def start_aiogram_bot(cardinal: Cardinal, cfg, context: dict) -> None:
    """
    Асинхронный запуск Telegram-бота и загрузка плагинов
    в ТОМ ЖЕ event loop, что и Cardinal.
    """

    # cfg может быть как dict, так и ConfigParser
    def cfg_get(section: str, option: str, fallback=None):
        if hasattr(cfg, "get"):
            try:
                return cfg.get(section, option, fallback=fallback)  # type: ignore[arg-type]
            except Exception:  # noqa: BLE001
                return fallback
        # dict-подобный
        sec = cfg.get(section, {})
        return sec.get(option, fallback)

    notifications_enabled = str(cfg_get("Telegram", "notifications", "true")).lower() in {
        "1",
        "true",
        "yes",
        "on",
    }

    if not notifications_enabled:
        logger.info("🤖 Telegram-бот отключён в конфигурации.")
        return

    token = (cfg_get("Telegram", "bot_token", "") or "").strip()
    admin_id_str = (cfg_get("Telegram", "admin_id", "0") or "0").strip()

    try:
        admin_id = int(admin_id_str)
    except Exception:  # noqa: BLE001
        admin_id = 0

    if not token:
        logger.warning("⚠️ Не задан Telegram токен — бот не будет запущен.")
        return

    # Инициализация aiogram-бота
    logger.info("🤖 Инициализация Telegram-бота (admin_id=%s)", admin_id)
    aio_bot = AioTGBot(token, admin_id, cardinal)
    cardinal.telegram = aio_bot

    # Обновляем контекст, чтобы плагины могли регистрировать свои роутеры
    context["dispatcher"] = aio_bot.dp
    context["bot"] = aio_bot.bot

    # Загрузка плагинов
    try:
        plugin_manager = PluginManager(context)
        cardinal.plugin_manager = plugin_manager
        plugin_manager.load_plugins()
        logger.info("🔌 Загружено плагинов: %s", len(plugin_manager.plugins))

        # Telegram-команды
        commands = [
            BotCommand(command="start", description="Главное меню"),
            BotCommand(command="status", description="Статус бота"),
            BotCommand(command="orders", description="Последние заказы"),
            BotCommand(command="chats", description="Непрочитанные чаты"),
            BotCommand(command="plugins", description="Список плагинов"),
            BotCommand(command="blacklist", description="Чёрный список"),
            BotCommand(command="create_lot", description="Создать лот (мастер)"),
            BotCommand(command="create_lot_cancel", description="Отмена создания лота"),
            BotCommand(command="plugin_diag", description="Диагностика плагинов"),
        ]
        await aio_bot.bot.set_my_commands(commands)
        logger.info("✅ Telegram-команды успешно зарегистрированы")

        # Уведомление в Telegram (если уже есть admin_id)
        try:
            cardinal._send_tg("🤖 Telegram-бот подключён. Уведомления активны.")
        except Exception:  # noqa: BLE001
            # Не падаем, если по какой-то причине не получилось
            pass
        logger.info("✅ Telegram подключён к Cardinal — уведомления активны.")
    except Exception as e:  # noqa: BLE001
        logger.error("💥 Ошибка при загрузке плагинов: %s", e, exc_info=True)

    # Запуск поллинга
    logger.info("🚀 Запуск aiogram Telegram-бота...")
    await aio_bot.run()


# ----------------- 5. Главная async-функция -----------------


async def main() -> None:
    logger.info("Загружаю configs/_main.cfg...")
    # Конфиг + first_setup при первом запуске
    MAIN_CFG = cfg_loader.load_or_setup_config()
    logger.info("Конфигурация загружена успешно.")

    # Уровень логирования из конфига
    try:
        log_level = MAIN_CFG.get("Other", "log_level", fallback="INFO").upper()
    except Exception:  # noqa: BLE001
        log_level = "INFO"

    logging.getLogger().setLevel(log_level)
    logger.info("Уровень логирования установлен на: %s", log_level)

    # ---------- StarVellAPI ----------
    try:
        # session_id лежит в конфиге в [StarVell] session_id
        try:
            session_id = MAIN_CFG.get("StarVell", "session_id", fallback="").strip()
        except Exception:  # noqa: BLE001
            # на всякий случай пробуем старый ключ
            try:
                session_id = MAIN_CFG.get("StarVell", "session", fallback="").strip()
            except Exception:
                session_id = ""

        api = StarVellAPI(session_id=session_id or None)
        logger.info("🌐 StarVellAPI инициализирован.")
    except Exception as e:  # noqa: BLE001
        logger.warning("⚠️ Не удалось инициализировать StarVellAPI: %s", e)
        api = None

    # ---------- Cardinal ----------
    from Utils.exceptions import StarVellBotException  # type: ignore

    cardinal = None
    try:
        cardinal = Cardinal(MAIN_CFG, {}, {}, {}, VERSION)
        cardinal = cardinal.init()
        logger.info("🌟 Ядро Cardinal (StarVell) инициализировано.")
    except StarVellBotException as e:
        logger.warning("⚠️ Ошибка при инициализации аккаунта StarVell: %s", e)
        # Создаём "пустой" Cardinal, чтобы хотя бы Telegram-бот работал
        cardinal = Cardinal(MAIN_CFG, {}, {}, {}, VERSION)
        cardinal.account = None
    except Exception as e:  # noqa: BLE001
        logger.error("💥 Не удалось инициализировать Cardinal: %s", e, exc_info=True)
        cardinal = Cardinal(MAIN_CFG, {}, {}, {}, VERSION)
        cardinal.account = None

    # Гарантируем, что у Cardinal есть словарь плагинов
    if not hasattr(cardinal, "plugins") or cardinal.plugins is None:
        cardinal.plugins = {}

    # ---------- Контекст ----------
    context: dict = {
        "config": MAIN_CFG,
        "cardinal": cardinal,
        "api": api,
    }

    tg_task = None

    try:
        # Запускаем Telegram-бота (если настроен токен)
        tg_task = asyncio.create_task(start_aiogram_bot(cardinal, MAIN_CFG, context))
        logger.info("🤖 Telegram (aiogram) бот запускается в текущем event loop")

        # ---------- Запуск ядра ----------
        # Запускаем Runner, только если аккаунт реально инициализирован
        if getattr(cardinal, "account", None) and getattr(
            cardinal.account, "is_initiated", False
        ):
            logger.info("🔧 Запуск ядра Nexus...")
            await cardinal.run()
        else:
            logger.warning("⚠️ Сессия StarVell не активна или аккаунт не инициализирован.")
            print("⚠️ Сессия устарела или не настроена. Обновите её через /session в Telegram.")
            # Держим процесс живым, чтобы Telegram-бот мог принять новую сессию
            try:
                await asyncio.sleep(3600)
            except asyncio.CancelledError:
                logger.info("🛑 Ожидание завершено (отмена задачи).")

    except asyncio.CancelledError:
        logger.info("🛑 Остановка по Ctrl+C")
    except Exception as e:  # noqa: BLE001
        logger.critical("💥 Произошла непредвиденная ошибка: %s", e, exc_info=True)
    finally:
        if tg_task and not tg_task.done():
            tg_task.cancel()
            with suppress(asyncio.CancelledError):
                await tg_task
        logger.info("Программа завершена.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Программа принудительно завершена (KeyboardInterrupt).")
