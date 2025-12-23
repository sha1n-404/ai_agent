import os
import sys
import subprocess
import platform
from colorama import Fore, Style, init

init()

def print_banner():
    banner = f"""
{Fore.CYAN}{Style.RESET_ALL}
"""
    print(banner)

def check_python_version():
    print(f"{Fore.YELLOW}Проверка версии Python...{Style.RESET_ALL}")
    
    if sys.version_info < (3, 8):
        print(f"{Fore.RED}Ошибка: Требуется Python 3.8 или выше{Style.RESET_ALL}")
        print(f"{Fore.RED}Текущая версия: {sys.version}{Style.RESET_ALL}")
        return False
    
    print(f"{Fore.GREEN}Python {sys.version.split()[0]} - OK{Style.RESET_ALL}")
    return True

def check_pip():
    print(f"{Fore.YELLOW}Проверка pip...{Style.RESET_ALL}")
    
    try:
        import pip
        print(f"{Fore.GREEN}pip - OK{Style.RESET_ALL}")
        return True
    except ImportError:
        print(f"{Fore.RED}Ошибка: pip не найден{Style.RESET_ALL}")
        return False

def install_requirements():
    print(f"{Fore.YELLOW}Установка зависимостей...{Style.RESET_ALL}")
    
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print(f"{Fore.GREEN}Зависимости установлены{Style.RESET_ALL}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"{Fore.RED}Ошибка установки зависимостей: {e}{Style.RESET_ALL}")
        return False

def create_directories():
    print(f"{Fore.YELLOW}Создание директорий...{Style.RESET_ALL}")
    
    directories = [
        "configs",
        "logs",
        "storage",
        "storage/cache",
        "storage/plugins",
        "storage/products",
        "plugins",
        "backups"
    ]
    
    for directory in directories:
        if not os.path.exists(directory):
            os.makedirs(directory)
            print(f"{Fore.GREEN}Создана директория: {directory}{Style.RESET_ALL}")
        else:
            print(f"{Fore.BLUE}Директория уже существует: {directory}{Style.RESET_ALL}")

def create_config_files():
    print(f"{Fore.YELLOW}Создание конфигурационных файлов...{Style.RESET_ALL}")
    
    if os.path.exists("configs/_main.cfg"):
        print(f"{Fore.BLUE}Конфигурационные файлы уже существуют{Style.RESET_ALL}")
        return True
    
    try:
        from first_setup import first_setup
        first_setup()
        print(f"{Fore.GREEN}Конфигурационные файлы созданы{Style.RESET_ALL}")
        return True
    except Exception as e:
        print(f"{Fore.RED}Ошибка создания конфигурационных файлов: {e}{Style.RESET_ALL}")
        return False

def create_start_scripts():
    print(f"{Fore.YELLOW}Создание скриптов запуска...{Style.RESET_ALL}")
    
    if platform.system() == "Windows":
        batch_content = """@echo off
title StarVellBot
python start.py
pause
"""
        with open("start.bat", "w", encoding="utf-8") as f:
            f.write(batch_content)
        print(f"{Fore.GREEN}Создан start.bat{Style.RESET_ALL}")
    
    shell_content = """#!/bin/bash
python3 start.py
"""
    with open("start.sh", "w", encoding="utf-8") as f:
        f.write(shell_content)
    
    if platform.system() != "Windows":
        os.chmod("start.sh", 0o755)
    
    print(f"{Fore.GREEN}Создан start.sh{Style.RESET_ALL}")

def main():
    print_banner()
    
    print(f"{Fore.CYAN}Добро пожаловать в установщик StarVellBot!{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}Этот скрипт поможет вам установить и настроить бота.{Style.RESET_ALL}\n")
    
    if not check_python_version():
        input("Нажмите Enter для выхода...")
        return
    
    if not check_pip():
        input("Нажмите Enter для выхода...")
        return
    
    if not install_requirements():
        input("Нажмите Enter для выхода...")
        return
    
    create_directories()
    
    if not create_config_files():
        input("Нажмите Enter для выхода...")
        return
    
    create_start_scripts()
    
    print(f"\n{Fore.GREEN}╔══════════════════════════════════════════════════════════════╗{Style.RESET_ALL}")
    print(f"{Fore.GREEN}║                    Установка завершена!                    ║{Style.RESET_ALL}")
    print(f"{Fore.GREEN}╚══════════════════════════════════════════════════════════════╝{Style.RESET_ALL}")
    
    print(f"\n{Fore.YELLOW}Следующие шаги:{Style.RESET_ALL}")
    print(f"1. Отредактируйте файлы в папке configs/")
    print(f"2. Укажите ваши данные для входа в StarVell")
    print(f"3. Настройте Telegram бота (опционально)")
    print(f"4. Запустите бота командой: python start.py")
    
    if platform.system() == "Windows":
        print(f"   или используйте: start.bat")
    else:
        print(f"   или используйте: ./start.sh")
    
    print(f"\n{Fore.CYAN}Удачного использования StarVellBot!{Style.RESET_ALL}")
    
    input("\nНажмите Enter для выхода...")

if __name__ == "__main__":
    main()
