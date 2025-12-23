import os
import logging
import configparser
import asyncio
import json
from contextlib import suppress

from Utils import config_loader
from cardinal import Cardinal
from tg_bot.aio_bot import AioTGBot
from core.plugin_manager import PluginManager
from StarVellAPI.api_create_lot import StarVellAPI
from aiogram.types import BotCommand

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("StarVell.Main")

CFG_PATH = "configs/_main.cfg"


def ensure_configs() -> dict:
    """Создаёт базовый конфиг при первом запуске и загружает его."""
    if not os.path.exists(CFG_PATH):
        os.makedirs("configs", exist_ok=True)
        cfg = configparser.ConfigParser()
        cfg["StarVell"] = {"session": ""}
        cfg["Telegram"] = {"bot_token": "", "admin_id": "0", "notifications": "true"}
        cfg["Other"] = {"language": "ru", "log_level": "INFO"}

        with open(CFG_PATH, "w", encoding="utf-8") as f:
            cfg.write(f)
        logger.info("🆕 Создан новый файл конфигурации configs/_main.cfg")

    return config_loader.load_main_config(CFG_PATH)


async def start_aiogram_bot(cardinal: Cardinal, cfg: dict, context: dict) -> None:
    """
    Асинхронный запуск Telegram-бота и плагинов в ТОМ ЖЕ event loop, что и Cardinal.
    """
    tg_cfg = cfg.get("Telegram", {})
    token = (tg_cfg.get("bot_token") or "").strip()
    admin_id_str = (tg_cfg.get("admin_id") or "0").strip()

    try:
        admin_id = int(admin_id_str)
    except Exception:
        admin_id = 0

    if not token or admin_id == 0:
        logger.warning("⚠️ Не задан Telegram токен или admin_id — бот не будет запущен.")
        return  # тихо завершаемся; уведомления отправляться не будут

    # Инициализация aiogram-бота
    aio_bot = AioTGBot(token, admin_id, cardinal)
    cardinal.telegram = aio_bot  # сразу подключаем к Cardinal

    # Обновляем контекст, чтобы плагины могли регистрировать свои роутеры
    context["dispatcher"] = aio_bot.dp
    context["bot"] = aio_bot.bot

    # Загрузка плагинов
    try:
        plugin_manager = PluginManager(context)
        cardinal.plugin_manager = plugin_manager
        plugin_manager.load_plugins()
        logger.info("✅ Плагины загружены успешно")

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

        # Подтверждение в Telegram
        cardinal._send_tg("🤖 Telegram-бот подключён. Уведомления активны.")
        logger.info("✅ Telegram подключён к Cardinal — уведомления активны.")

    except Exception as e:
        logger.error("💥 Ошибка при загрузке плагинов: %s", e, exc_info=True)

    # Запуск поллинга
    logger.info("🚀 Запуск aiogram Telegram-бота...")
    await aio_bot.run()


async def main():
    print("🚀 Запуск StarVell Bot...\n")

    # 1️⃣ Загрузка конфигов
    cfg = ensure_configs()

    # 2️⃣ Инициализация Cardinal
    try:
        cardinal = Cardinal(cfg, {}, {}, {}, "1.0.0").init()
        logger.info("✅ Cardinal инициализирован успешно")
    except Exception as e:
        logger.warning("⚠️ Ошибка при инициализации Cardinal: %s", e)
        cardinal = Cardinal(cfg, {}, {}, {}, "1.0.0")
        cardinal.running = False

    if not hasattr(cardinal, "plugins"):
        cardinal.plugins = {}

    # 3️⃣ Загрузка session.json для API
    session_id = None
    for p in ("session.json", os.path.join("StarVellAPI", "session.json")):
        if os.path.exists(p):
            try:
                with open(p, "r", encoding="utf-8") as f:
                    data = json.load(f)
                session_id = data.get("session") or data.get("session_id")
                if session_id:
                    break
            except Exception:
                pass

    if not session_id:
        logger.warning("⚠️ Не удалось найти session.json — некоторые функции API будут недоступны.")

    # 4️⃣ Инициализация StarVell API
    api = StarVellAPI(session_id=session_id)

    # 5️⃣ Контекст для плагинов
    context = {
        "cfg": cfg,
        "cardinal": cardinal,
        "api": api,
    }

    # 6️⃣ Запускаем aiogram-бота в текущем event loop (НЕ поток!)
    tg_task = asyncio.create_task(start_aiogram_bot(cardinal, cfg, context))
    logger.info("🤖 Telegram (aiogram) бот запускается в текущем event loop")

    # 7️⃣ Асинхронный запуск ядра (Runner)
    if cardinal and cardinal.account and getattr(cardinal.account, "is_initiated", False):
        logger.info("🔧 Запуск ядра Nexus...")
        try:
            await cardinal.run()
        except asyncio.CancelledError:
            logger.info("🛑 Остановка ядра по Ctrl+C")
        except Exception as e:
            logger.error("💥 Критическая ошибка Nexus: %s", e, exc_info=True)
        finally:
            if not tg_task.done():
                tg_task.cancel()
                with suppress(asyncio.CancelledError):
                    await tg_task
    else:
        logger.warning("⚠️ Сессия не активна. Ожидание обновления...")
        print("⚠️ Сессия устарела. Обновите её через /session в Telegram.")
        try:
            await asyncio.sleep(3600)
        except asyncio.CancelledError:
            logger.info("🛑 Завершение по Ctrl+C")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("🛑 Завершение по Ctrl+C")
    except Exception as e:
        logger.critical("💥 Фатальная ошибка: %s", e, exc_info=True)
