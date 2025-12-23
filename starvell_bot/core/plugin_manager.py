import importlib
import logging
import traceback
from pathlib import Path
from typing import Any, Dict, Optional

logger = logging.getLogger("PluginManager")


class PluginManager:
    """
    Система управления плагинами для StarVellBot (aiogram 3.x).

    Поддерживается три стиля плагинов:
    1. Новый:   attach(dp=Dispatcher, bot=Bot, context=dict)
    2. Старый:  register(cardinal)
    3. Класс:   class Plugin: ...
    """

    def __init__(self, context: Optional[dict] = None, plugins_dir: str = "plugins") -> None:
        self.context: dict = context or {}
        self.plugins_dir: str = plugins_dir
        self.plugins: Dict[str, Any] = {}
        self.routers = []  # список роутеров от плагинов

    # ------------------------------------------------------------------

    def load_plugins(self) -> Dict[str, Any]:
        """Загружает и инициализирует плагины из папки plugins/."""
        path = Path(self.plugins_dir)
        if not path.exists():
            logger.warning("⚠️ Папка %s не найдена, создаю...", self.plugins_dir)
            path.mkdir(parents=True, exist_ok=True)
            return self.plugins

        for file in path.glob("*.py"):
            module_name = file.stem
            if module_name.startswith("_"):
                continue

            try:
                logger.info("🧩 Загружаю плагин: %s", module_name)
                module = importlib.import_module(f"{self.plugins_dir}.{module_name}")

                # === Новый стиль с attach() для aiogram ===
                if hasattr(module, "attach"):
                    cardinal = self.context.get("cardinal")
                    dp = self.context.get("dispatcher")
                    bot = self.context.get("bot")

                    if dp is None:
                        logger.error(
                            "❌ Плагин %s не смог подключиться: `dp` (Dispatcher) не передан.",
                            module_name,
                        )
                    else:
                        try:
                            module.attach(dp=dp, bot=bot, context=self.context)
                        except Exception as e:  # noqa: BLE001
                            logger.error("❌ Ошибка в attach() плагина %s: %s", module_name, e)
                            traceback.print_exc()
                        else:
                            if cardinal is not None and hasattr(cardinal, "plugins"):
                                for key, plugin_inst in getattr(cardinal, "plugins", {}).items():
                                    if key not in self.plugins:
                                        self.plugins[key] = plugin_inst
                                        logger.info("✅ %s успешно загружен (attach-style)", key)
                    continue

                # === Старый стиль с register() ===
                if hasattr(module, "register"):
                    cardinal = self.context.get("cardinal")
                    if cardinal is not None:
                        try:
                            module.register(cardinal)
                        except Exception as e:  # noqa: BLE001
                            logger.error("❌ Ошибка в register() плагина %s: %s", module_name, e)
                            traceback.print_exc()
                        else:
                            if hasattr(cardinal, "plugins"):
                                for key, plugin_inst in getattr(cardinal, "plugins", {}).items():
                                    if key not in self.plugins:
                                        self.plugins[key] = plugin_inst
                            self.plugins[module_name] = module
                            logger.info("✅ %s зарегистрирован (register-style)", module_name)
                    else:
                        logger.error(
                            "❌ Невозможно зарегистрировать плагин %s: в контексте нет `cardinal`.",
                            module_name,
                        )
                    continue

                # === Старый стиль через класс Plugin ===
                if hasattr(module, "Plugin"):
                    try:
                        plugin = module.Plugin(self.context)  # type: ignore[call-arg]
                    except Exception as e:  # noqa: BLE001
                        logger.error("❌ Ошибка при создании Plugin из %s: %s", module_name, e)
                        traceback.print_exc()
                    else:
                        self.plugins[module_name] = plugin
                        plugin_name = getattr(plugin, "name", module_name)
                        logger.info("✅ %s загружен (class-style)", plugin_name)
                    continue

                logger.warning("⚠️ В %s.py нет attach/register/Plugin — пропускаю", module_name)

            except Exception as e:  # noqa: BLE001
                logger.error("❌ Ошибка при загрузке %s: %s", module_name, e)
                traceback.print_exc()

        logger.info("🔗 Загружено плагинов: %s", len(self.plugins))
        return self.plugins

    # ------------------------------------------------------------------

    def get_plugin(self, name: str) -> Optional[Any]:
        """Получить плагин по имени или по популярным алиасам."""
        return (
            self.plugins.get(name)
            or self.plugins.get(f"{name}_pro")
            or self.plugins.get("create_lot_pro")
            or self.plugins.get("create_lot")
        )

    # ------------------------------------------------------------------

    def unload_plugin(self, name: str) -> None:
        """Выгрузить (отключить) плагин по имени."""
        if name in self.plugins:
            del self.plugins[name]
            logger.info("🧹 Плагин %s выгружен", name)
