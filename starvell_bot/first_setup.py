"""
Первоначальная интерактивная настройка StarVellBot.
Создаёт configs/_main.cfg и заполняет базовые параметры.
"""

import os
import configparser
from colorama import Fore, Style, init as colorama_init
import re

# Пытаемся импортировать "умную" проверку прокси из Utils.cardinal_tools.
# Если файла нет — используем тихую заглушку без вывода ошибок.
try:
    from Utils.cardinal_tools import validate_proxy  # type: ignore
except Exception:  # noqa: BLE001

    def validate_proxy(proxy_str: str):
        """
        Простейший парсер строки прокси.
        Поддерживает:
            login:password@ip:port
            ip:port
        Бросает ValueError, если формат не распознан.
        """
        if "@" in proxy_str and ":" in proxy_str:
            auth, conn = proxy_str.split("@", 1)
            user, pwd = auth.split(":", 1)
            ip, port = conn.split(":", 1)
            return user, pwd, ip, port
        if ":" in proxy_str:
            ip, port = proxy_str.split(":", 1)
            return "", "", ip, port
        raise ValueError("Неверный формат прокси")


# Конфиг по умолчанию
default_config = {
    "StarVell": {
        "session_id": "",
    },
    "Telegram": {
        "bot_token": "",
        "admin_id": "0",              # заполним автоматически позже по activation_password
        "notifications": "false",
        "activation_password": "",    # новый параметр
    },
    "Proxy": {
        "enable": "0",
        "check": "1",
        "login": "",
        "password": "",
        "ip": "",
        "port": "",
    },
    "Other": {
        "language": "ru",
        "log_level": "INFO",
    },
}


def first_setup() -> None:
    colorama_init(autoreset=True)
    print(f"\n{Fore.CYAN}=== Первоначальная настройка StarVellBot ==={Style.RESET_ALL}\n")

    # 1. Директории
    dirs = [
        "configs",
        "logs",
        "storage",
        "storage/cache",
        "storage/plugins",
        "storage/products",
        "plugins",
    ]
    print(f"{Fore.YELLOW}Создаю необходимые директории...{Style.RESET_ALL}")
    for directory in dirs:
        os.makedirs(directory, exist_ok=True)
    print(f"{Fore.GREEN}Директории созданы.{Style.RESET_ALL}")

    config = configparser.ConfigParser()
    config.read_dict(default_config)

    # 2. StarVell session_id
    print(f"\n{Fore.CYAN}Введите данные для подключения к StarVell:{Style.RESET_ALL}")
    session_id = ""
    while not session_id:
        session_id = input(f"{Fore.GREEN}Session ID StarVell: {Style.RESET_ALL}").strip()
        if not session_id:
            print(f"{Fore.RED}Session ID не может быть пустым.{Style.RESET_ALL}")
    config.set("StarVell", "session_id", session_id)

    # 3. Telegram
    print(f"\n{Fore.CYAN}Настройка Telegram-бота:{Style.RESET_ALL}")
    bot_token = input(
        f"{Fore.GREEN}Bot token (или оставь пустым, чтобы отключить Telegram): {Style.RESET_ALL}"
    ).strip()

    if bot_token:
        # Запрашиваем пароль активации, без него админ сам не выставится
        activation_password = ""
        while not activation_password:
            activation_password = input(
                f"{Fore.GREEN}Пароль для активации бота (слово/фраза, которую должен написать админ): {Style.RESET_ALL}"
            ).strip()
            if not activation_password:
                print(f"{Fore.RED}Пароль активации не может быть пустым.{Style.RESET_ALL}")

        config.set("Telegram", "bot_token", bot_token)
        config.set("Telegram", "activation_password", activation_password)

        # admin_id на этом этапе не знаем — оставляем "0"
        config.set("Telegram", "admin_id", "0")

        # включаем уведомления
        config.set("Telegram", "notifications", "true")
        print(f"{Fore.GREEN}Telegram-уведомления включены. Админ будет установлен после ввода пароля активации в боте.{Style.RESET_ALL}")
    else:
        # Телеграм отключён
        config.set("Telegram", "bot_token", "")
        config.set("Telegram", "admin_id", "0")
        config.set("Telegram", "notifications", "false")
        config.set("Telegram", "activation_password", "")
        print(f"{Fore.YELLOW}Telegram-уведомления отключены.{Style.RESET_ALL}")

    # 4. Язык
    print(f"\n{Fore.CYAN}Выберите язык интерфейса:{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}1. Русский (ru)\n2. English (en)\n3. Українська (uk){Style.RESET_ALL}")
    lang_choice = input(f"{Fore.GREEN}Выберите язык (1-3): {Style.RESET_ALL}").strip()
    language = {"1": "ru", "2": "en", "3": "uk"}.get(lang_choice, "ru")
    config.set("Other", "language", language)

    # 5. Прокси (опционально)
    print(f"\n{Fore.CYAN}Настройка прокси (опционально):{Style.RESET_ALL}")
    while True:
        print(
            f"{Fore.YELLOW}Если хочешь использовать IPv4-прокси — укажи их в формате "
            f"login:password@ip:port или ip:port.\n"
            f"Если не нужны — просто нажми Enter.{Style.RESET_ALL}"
        )
        proxy = input(f"{Fore.GREEN}Прокси: {Style.RESET_ALL}").strip()

        if proxy:
            try:
                login, password, ip, port = validate_proxy(proxy)
                config.set("Proxy", "enable", "1")
                config.set("Proxy", "check", "1")
                config.set("Proxy", "login", login)
                config.set("Proxy", "password", password)
                config.set("Proxy", "ip", ip)
                config.set("Proxy", "port", port)
                print(f"{Fore.GREEN}Прокси успешно добавлен.{Style.RESET_ALL}")
                break
            except Exception as e:  # noqa: BLE001
                print(
                    f"\n{Fore.RED}Неверный формат прокси. Попробуй ещё раз! Ошибка: {e}{Style.RESET_ALL}"
                )
                continue
        else:
            config.set("Proxy", "enable", "0")
            print(f"{Fore.YELLOW}Прокси не используется.{Style.RESET_ALL}")
            break

    # 6. Сохранение
    config_path = os.path.join("configs", "_main.cfg")
    try:
        with open(config_path, "w", encoding="utf-8") as f:
            config.write(f)
        print(f"\n{Fore.GREEN}Конфигурация успешно сохранена в {config_path}{Style.RESET_ALL}")
    except Exception as e:  # noqa: BLE001
        print(f"\n{Fore.RED}Не удалось сохранить конфигурацию: {e}{Style.RESET_ALL}")


if __name__ == "__main__":
    first_setup()
