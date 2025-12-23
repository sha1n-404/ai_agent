import os
import configparser
from first_setup import first_setup


def load_or_setup_config():
    """
    Загружает configs/_main.cfg.
    Если файла нет или не заполнен session_id — запускает first_setup().
    """
    config_path = os.path.join("configs", "_main.cfg")

    # Если конфига нет — запускаем мастер настройки
    if not os.path.exists(config_path):
        print("Конфигурация не найдена. Запускаю первоначальную настройку...")
        first_setup()
        return load_or_setup_config()

    config = configparser.ConfigParser()
    config.read(config_path, encoding="utf-8")

    # Если нет session_id — тоже запускаем мастер
    if (not config.has_option("StarVell", "session_id")
            or not config.get("StarVell", "session_id").strip()):
        print("Не найден session_id в конфигурации. Перезапускаю настройку...")
        first_setup()
        return load_or_setup_config()

    print("Конфигурация загружена успешно.")
    return config
