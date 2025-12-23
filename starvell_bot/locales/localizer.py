import os
import json
from typing import Dict, Any

class Localizer:
    """Класс для локализации текстов"""
    
    def __init__(self, language: str = "ru"):
        self.language = language
        self.translations = {}
        self.load_translations()
    
    def load_translations(self):
        """Загружает переводы"""
        locales_dir = os.path.dirname(__file__)
        
        # Загружаем русский язык по умолчанию
        ru_file = os.path.join(locales_dir, "ru.py")
        if os.path.exists(ru_file):
            try:
                import importlib.util
                spec = importlib.util.spec_from_file_location("ru", ru_file)
                ru_module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(ru_module)
                self.translations["ru"] = ru_module.TRANSLATIONS
            except Exception as e:
                print(f"Ошибка загрузки русского языка: {e}")
                self.translations["ru"] = {}
        
        # Загружаем английский язык
        en_file = os.path.join(locales_dir, "en.py")
        if os.path.exists(en_file):
            try:
                import importlib.util
                spec = importlib.util.spec_from_file_location("en", en_file)
                en_module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(en_module)
                self.translations["en"] = en_module.TRANSLATIONS
            except Exception as e:
                print(f"Ошибка загрузки английского языка: {e}")
                self.translations["en"] = {}
        
        # Загружаем украинский язык
        uk_file = os.path.join(locales_dir, "uk.py")
        if os.path.exists(uk_file):
            try:
                import importlib.util
                spec = importlib.util.spec_from_file_location("uk", uk_file)
                uk_module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(uk_module)
                self.translations["uk"] = uk_module.TRANSLATIONS
            except Exception as e:
                print(f"Ошибка загрузки украинского языка: {e}")
                self.translations["uk"] = {}
    
    def translate(self, key: str, **kwargs) -> str:
        """Переводит ключ на текущий язык"""
        if self.language not in self.translations:
            self.language = "ru"
        
        translation = self.translations[self.language].get(key, key)
        
        # Заменяем параметры
        if kwargs:
            try:
                translation = translation.format(**kwargs)
            except (KeyError, ValueError):
                pass
        
        return translation
    
    def get_available_languages(self) -> list:
        """Возвращает список доступных языков"""
        return list(self.translations.keys())
