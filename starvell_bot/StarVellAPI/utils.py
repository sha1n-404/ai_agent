# utils.py
"""
Оптимизированный набор вспомогательных функций.
- Импорты вынесены в начало файла.
- Добавлено логирование для отладки ошибок.
- Регулярные выражения предварительно скомпилированы.
"""

import os
import shutil
import time
import json
import hashlib
import re
import datetime
import logging
from typing import List, Dict, Any, Optional

# Настройка логгера
logger = logging.getLogger(__name__)

# --- Предварительно скомпилированные Regex ---
RE_INVALID_FILENAME = re.compile(r'[<>:"/\\|?*]')
RE_VALID_EMAIL = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
RE_VALID_URL = re.compile(r'^https?://(?:[-\w.])+(?:\:[0-9]+)?(?:/(?:[\w/_.])*(?:\?(?:[\w&=%.])*)?(?:\#(?:[\w.])*)?)?$')
RE_PARSE_PRICE = re.compile(r'[^\d.,]')

# --- Функции работы с файлами и директориями ---

def create_directories(directories: List[str]):
    """Создает одну или несколько директорий, если они не существуют."""
    for directory in directories:
        try:
            if not os.path.exists(directory):
                os.makedirs(directory)
        except OSError as e:
            logger.error(f"Не удалось создать директорию {directory}: {e}")

def backup_file(file_path: str, backup_dir: str = "backups") -> bool:
    """Создает резервную копию файла с временной меткой."""
    if not os.path.exists(file_path):
        logger.warning(f"Файл для бэкапа не найден: {file_path}")
        return False
    
    create_directories([backup_dir])
    
    filename = os.path.basename(file_path)
    timestamp = int(time.time())
    backup_path = os.path.join(backup_dir, f"{filename}.{timestamp}")
    
    try:
        shutil.copy2(file_path, backup_path)
        logger.info(f"Файл {file_path} скопирован в {backup_path}")
        return True
    except (IOError, shutil.Error) as e:
        logger.error(f"Не удалось скопировать {file_path} в {backup_path}: {e}")
        return False

def calculate_file_hash(file_path: str, algorithm: str = 'md5') -> str:
    """Вычисляет хэш файла (md5 или sha256)."""
    hash_obj = hashlib.new(algorithm)
    try:
        with open(file_path, 'rb') as f:
            while chunk := f.read(8192):
                hash_obj.update(chunk)
        return hash_obj.hexdigest()
    except IOError as e:
        logger.error(f"Ошибка чтения файла для хэширования {file_path}: {e}")
        return ""
    except ValueError:
        logger.error(f"Неподдерживаемый алгоритм хэширования: {algorithm}")
        return ""

def save_json(data: Dict[str, Any], file_path: str) -> bool:
    """Безопасно сохраняет dict в JSON файл."""
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except (IOError, TypeError) as e:
        logger.error(f"Не удалось сохранить JSON в {file_path}: {e}")
        return False

def load_json(file_path: str) -> Optional[Dict[str, Any]]:
    """Безопасно загружает JSON из файла."""
    if not os.path.exists(file_path):
        logger.debug(f"JSON файл не найден: {file_path}")
        return None
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (IOError, json.JSONDecodeError) as e:
        logger.error(f"Не удалось загрузить JSON из {file_path}: {e}")
        return None

def get_file_size(file_path: str) -> int:
    """Возвращает размер файла в байтах."""
    try:
        return os.path.getsize(file_path)
    except OSError as e:
        logger.error(f"Не удалось получить размер файла {file_path}: {e}")
        return 0

# --- Функции форматирования ---

def format_time(seconds: int) -> str:
    """Форматирует секунды в читаемый формат (дни, часы, минуты)."""
    if seconds < 60:
        return f"{int(seconds)} сек"
    
    minutes, seconds = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    days, hours = divmod(hours, 24)
    
    parts = []
    if days > 0:
        parts.append(f"{days} д")
    if hours > 0:
        parts.append(f"{hours} ч")
    if minutes > 0 and days == 0: # Не показываем минуты, если есть дни
        parts.append(f"{minutes} мин")
        
    return " ".join(parts) if parts else "0 сек"

def clean_filename(filename: str) -> str:
    """Очищает имя файла от недопустимых символов."""
    filename = RE_INVALID_FILENAME.sub('_', filename)
    filename = filename.strip().rstrip('.')
    # Ограничение на макс. длину имени файла (ОС обычно имеют лимит ~255)
    return filename[:250]

def format_price(price: float, currency: str = "RUB") -> str:
    """Форматирует цену в строку с символом валюты."""
    symbols = {"RUB": "₽", "USD": "$", "EUR": "€"}
    symbol = symbols.get(currency, currency)
    
    if currency in symbols:
        return f"{price:,.2f} {symbol}".replace(",", " ")
    else:
        return f"{price:,.2f} {symbol}".replace(",", " ")

def parse_price(price_str: str) -> float:
    """Извлекает числовое значение цены из строки."""
    cleaned = RE_PARSE_PRICE.sub('', price_str)
    cleaned = cleaned.replace(',', '.')
    try:
        return float(cleaned)
    except ValueError:
        return 0.0

def format_datetime(timestamp: int) -> str:
    """Конвертирует timestamp в строку YYYY-MM-DD HH:MM:SS."""
    try:
        return datetime.datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M:%S")
    except (OSError, ValueError):
        return str(timestamp) # Возвращаем как есть, если дата некорректна

def truncate_text(text: str, max_length: int = 100) -> str:
    """Обрезает текст до max_length, добавляя ..."""
    if len(text) <= max_length:
        return text
    return text[:max_length-3].rstrip() + "..."

def format_file_size(size_bytes: int) -> str:
    """Форматирует размер файла (B, KB, MB, GB)."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    size_kb = size_bytes / 1024
    if size_kb < 1024:
        return f"{size_kb:.1f} KB"
    size_mb = size_kb / 1024
    if size_mb < 1024:
        return f"{size_mb:.1f} MB"
    size_gb = size_mb / 1024
    return f"{size_gb:.1f} GB"

# --- Функции валидации и утилиты ---

def safe_get(data: Dict[str, Any], key: str, default: Any = None) -> Any:
    """Безопасное получение значения из словаря."""
    return data.get(key, default)

def is_valid_email(email: str) -> bool:
    """Проверяет, является ли строка валидным email."""
    return RE_VALID_EMAIL.match(email) is not None

def is_valid_url(url: str) -> bool:
    """Проверяет, является ли строка валидным URL."""
    return RE_VALID_URL.match(url) is not None

def get_timestamp() -> int:
    """Возвращает текущий UNIX timestamp в секундах."""
    return int(time.time())

# --- Функции для работы с PID (требуют psutil) ---

def create_pid_file(pid_file_path: str) -> bool:
    """Создает PID-файл с ID текущего процесса."""
    try:
        with open(pid_file_path, 'w') as f:
            f.write(str(os.getpid()))
        return True
    except IOError as e:
        logger.error(f"Не удалось создать PID-файл {pid_file_path}: {e}")
        return False

def remove_pid_file(pid_file_path: str) -> bool:
    """Удаляет PID-файл."""
    try:
        if os.path.exists(pid_file_path):
            os.remove(pid_file_path)
        return True
    except OSError as e:
        logger.error(f"Не удалось удалить PID-файл {pid_file_path}: {e}")
        return False

def check_pid_file(pid_file_path: str) -> bool:
    """Проверяет, существует ли PID-файл и активен ли процесс."""
    try:
        import psutil
    except ImportError:
        logger.warning("Библиотека psutil не установлена. 'check_pid_file' не будет работать.")
        return False
        
    try:
        if not os.path.exists(pid_file_path):
            return False
        
        with open(pid_file_path, 'r') as f:
            pid = int(f.read().strip())
        
        return psutil.pid_exists(pid)
    except (IOError, ValueError, psutil.Error) as e:
        logger.error(f"Ошибка проверки PID-файла {pid_file_path}: {e}")
        return False