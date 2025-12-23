import os
import sys
from colorama import Fore, Style, init
from first_setup import first_setup

init()

def print_banner():
    banner = f"""
{Fore.CYAN}╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║                    Перенастройка                             ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝{Style.RESET_ALL}
"""
    print(banner)

def main():
    print_banner()
    
    if os.path.exists("configs/_main.cfg"):
        print(f"{Fore.YELLOW}Найдена существующая конфигурация.{Style.RESET_ALL}")
        choice = input(f"{Fore.GREEN}Перезаписать? (y/n): {Style.RESET_ALL}").strip().lower()
        
        if choice not in ['y', 'yes', 'да', 'д']:
            print(f"{Fore.YELLOW}Отмена перенастройки.{Style.RESET_ALL}")
            return
        
        import shutil
        if os.path.exists("configs/_main.cfg"):
            shutil.copy2("configs/_main.cfg", "configs/_main.cfg.backup")
            print(f"{Fore.GREEN}Создана резервная копия: configs/_main.cfg.backup{Style.RESET_ALL}")
    
    print(f"\n{Fore.CYAN}Запуск интерактивной настройки...{Style.RESET_ALL}")
    first_setup()
    
    print(f"\n{Fore.GREEN}Перенастройка завершена!{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}Теперь вы можете запустить бота командой: python start.py{Style.RESET_ALL}")

if __name__ == "__main__":
    main()
