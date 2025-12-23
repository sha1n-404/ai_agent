"""
Утилиты для StarVellAPI
"""

import re
import random
import string
import time
from typing import Dict, Any

class RegularExpressions:
    """Регулярные выражения для парсинга сообщений"""
    
    def __init__(self):
        # Системные сообщения
        self.ORDER_PURCHASED = re.compile(r"Заказ #(\d+) оплачен")
        self.ORDER_PURCHASED2 = re.compile(r"покупатель")
        self.ORDER_CONFIRMED = re.compile(r"Заказ #(\d+) подтвержден")
        self.ORDER_CONFIRMED_BY_ADMIN = re.compile(r"Заказ #(\d+) подтвержден администратором")
        self.ORDER_REOPENED = re.compile(r"Заказ #(\d+) переоткрыт")
        
        # Отзывы
        self.NEW_FEEDBACK = re.compile(r"Новый отзыв к заказу #(\d+)")
        self.NEW_FEEDBACK_ANSWER = re.compile(r"Ответ на отзыв к заказу #(\d+)")
        self.FEEDBACK_CHANGED = re.compile(r"Отзыв к заказу #(\d+) изменен")
        self.FEEDBACK_DELETED = re.compile(r"Отзыв к заказу #(\d+) удален")
        self.FEEDBACK_ANSWER_CHANGED = re.compile(r"Ответ на отзыв к заказу #(\d+) изменен")
        self.FEEDBACK_ANSWER_DELETED = re.compile(r"Ответ на отзыв к заказу #(\d+) удален")
        
        # Возвраты
        self.REFUND = re.compile(r"Возврат по заказу #(\d+)")
        self.PARTIAL_REFUND = re.compile(r"Частичный возврат по заказу #(\d+)")
        self.REFUND_BY_ADMIN = re.compile(r"Возврат по заказу #(\d+) администратором")
        
        # Другие
        self.DISCORD = re.compile(r"Discord")
        self.DEAR_VENDORS = re.compile(r"Уважаемые продавцы")
        self.ORDER_ID = re.compile(r"#(\d+)")
        self.PRODUCTS_AMOUNT = re.compile(r"(\d+)\s*шт")

def random_tag(length: int = 16) -> str:
    """Генерирует случайный тег"""
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))

def format_price(price: float, currency: str = "RUB") -> str:
    """Форматирует цену"""
    if currency == "RUB":
        return f"{price:.2f} ₽"
    elif currency == "USD":
        return f"${price:.2f}"
    elif currency == "EUR":
        return f"€{price:.2f}"
    else:
        return f"{price:.2f} {currency}"

def parse_price(price_str: str) -> float:
    """Парсит цену из строки"""
    # Удаляем все символы кроме цифр, точек и запятых
    cleaned = re.sub(r'[^\d.,]', '', price_str)
    # Заменяем запятую на точку
    cleaned = cleaned.replace(',', '.')
    try:
        return float(cleaned)
    except ValueError:
        return 0.0

def get_timestamp() -> int:
    """Возвращает текущий timestamp"""
    return int(time.time())

def safe_get(data: Dict[str, Any], key: str, default: Any = None) -> Any:
    """Безопасное получение значения из словаря"""
    try:
        return data.get(key, default)
    except (KeyError, TypeError):
        return default
