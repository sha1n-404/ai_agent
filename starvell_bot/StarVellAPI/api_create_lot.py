import json
import requests
from typing import Dict, Any, Optional, List
from .starvell_config_FINAL_v14 import CATEGORY_IDS, build_basic_attributes, build_numeric_attributes


class StarVellAPI:
    """
    Публичный интерфейс для взаимодействия с https://starvell.com API.
    Поддерживает:
      - health_check
      - получение профиля
    """

    BASE_URL = "https://starvell.com/api"

    def __init__(self, session_id: str):
        self.session_id = session_id
        self.session = requests.Session()
        self.session.cookies.set("session", session_id, domain="starvell.com", path="/")
        self.session.headers.update({
            "User-Agent": "StarVellAPI/1.0",
            "Accept": "application/json",
            "Content-Type": "application/json"
        })

    # --------------------------------------------------------------------------
    # 🔹 БАЗОВЫЕ МЕТОДЫ
    # --------------------------------------------------------------------------
    def health_check(self) -> bool:
        """Проверяет доступность API"""
        try:
            r = self.session.get(f"{self.BASE_URL}/health-check", timeout=10)
            return r.status_code == 200
        except Exception:
            return False

    def get_profile(self) -> Optional[Dict[str, Any]]:
        """Получает профиль пользователя"""
        try:
            r = self.session.get(f"{self.BASE_URL}/users-profile", timeout=15)
            if r.status_code == 200:
                return r.json()
            return None
        except Exception:
            return None

#     # --------------------------------------------------------------------------
#     # 🔹 ЛОТЫ
#     # --------------------------------------------------------------------------
#     def create_lot(self,
#                    game_slug: str,
#                    product_slug: str,
#                    price: int,
#                    title: str,
#                    description: str,
#                    numeric_values: Optional[Dict[str, Any]] = None,
#                    availability: int = 1,
#                    delivery_min: int = 1,
#                    delivery_max: int = 10) -> Optional[Dict[str, Any]]:
#         """
#         Создаёт новый лот на основе категории и подкатегории.
#         """

#         # 1. Поиск категории
#         category_data = CATEGORY_IDS.get(game_slug, {})
#         if not category_data or product_slug not in category_data:
#             print(f"❌ Не найдена категория {game_slug}/{product_slug}")
#             return None

#         category_id = category_data[product_slug]["id"]

#         # 2. Сбор атрибутов
#         basic_attrs = build_basic_attributes(game_slug, product_slug)
#         numeric_attrs = build_numeric_attributes(game_slug, product_slug, numeric_values or {})

#         # 3. Формирование payload
#         payload = {
#             "type": "LOT",
#             "categoryId": category_id,
#             "price": str(price),
#             "isActive": True,
#             "availability": availability,
#             "goods": [],
#             "basicAttributes": basic_attrs,
#             "numericAttributes": numeric_attrs,
#             "deliveryTime": {
#                 "from": {"unit": "MINUTES", "value": delivery_min},
#                 "to": {"unit": "MINUTES", "value": delivery_max}
#             },
#             "descriptions": {
#                 "rus": {
#                     "briefDescription": title,
#                     "description": description
#                 }
#             },
#             "postPaymentMessage": "Спасибо за покупку!"
#         }

#         # 4. Отправка
#         try:
#             r = self.session.post(f"{self.BASE_URL}/offers/create", json=payload, timeout=20)
#             if r.status_code in (200, 201):
#                 return r.json()
#             else:
#                 print(f"⚠️ Ошибка создания лота: {r.status_code} | {r.text}")
#                 return None
#         except Exception as e:
#             print(f"❌ Ошибка при создании лота: {e}")
#             return None

#     def get_my_lots(self) -> List[Dict[str, Any]]:
#         """Получает список своих лотов"""
#         try:
#             r = self.session.get(f"{self.BASE_URL}/offers/my?page=1", timeout=20)
#             if r.status_code == 200:
#                 js = r.json()
#                 if isinstance(js, dict):
#                     return js.get("items", [])
#             return []
#         except Exception:
#             return []

#     def delete_lot(self, lot_id: int) -> bool:
#         """Удаляет лот по ID"""
#         try:
#             r = self.session.post(f"{self.BASE_URL}/offers/{lot_id}/delete", timeout=15)
#             if r.status_code == 200:
#                 print(f"🗑️ Лот {lot_id} успешно удалён")
#                 return True
#             else:
#                 print(f"⚠️ Ошибка удаления {lot_id}: {r.status_code}")
#                 return False
#         except Exception as e:
#             print(f"❌ Ошибка удаления {lot_id}: {e}")
#             return False


# # --------------------------------------------------------------------------
# # 🧪 Пример теста
# # --------------------------------------------------------------------------
# if __name__ == "__main__":
#     SESSION_ID = input("Введите session_id: ").strip()
#     api = StarVellAPI(SESSION_ID)
#     print("Проверка профиля...")
#     print(api.get_profile())
