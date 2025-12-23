"""
События StarVellAPI

Важно:
- InitialChatEvent и другие чат-события теперь принимают
  и ChatShortcut, и сырой dict из chat.json.
- NewMessageEvent хранит types.Message.
"""

import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Union

from ..common import utils
from ..common.enums import EventTypes
from StarVellAPI.common import types

import logging
logger = logging.getLogger("StarVellAPI.events")


# ---------------------------------------------------------
# Упрощённые локальные сущности
# ---------------------------------------------------------

@dataclass
class ChatShortcut:
    chat_id: str
    name: str
    last_message: str
    unread_count: int = 0
    total_messages: int = 0
    unread: bool = False
    icon: Optional[str] = None
    raw: Optional[Dict[str, Any]] = None


def chat_shortcut_from_dict(d: Dict[str, Any]) -> ChatShortcut:
    chat_id = str(d.get("id") or d.get("chatId") or "")
    participants = d.get("participants") or []
    # имя чата для отображения — просто список участников
    names = []
    for p in participants:
        try:
            names.append(p.get("username"))
        except Exception:
            pass
    name = ", ".join([n for n in names if n]) or chat_id

    last = d.get("lastMessage") or {}
    last_text = str(last.get("content") or "")
    unread_count = int(d.get("unreadMessageCount") or 0)

    return ChatShortcut(
        chat_id=chat_id,
        name=name,
        last_message=last_text,
        unread_count=unread_count,
        unread=unread_count > 0,
        icon=None,
        raw=d,
    )


@dataclass
class OrderShortcut:
    id: str
    description: str
    price: float
    currency: Any
    buyer_username: str
    buyer_id: int
    count: int
    status: Any
    created_at: float
    extra1: str
    extra2: Any
    extra3: str


# ---------------------------------------------------------
# Base
# ---------------------------------------------------------

class BaseEvent:
    def __init__(self, runner_tag: str, event_type: EventTypes, event_time: Optional[float] = None):
        self.runner_tag = runner_tag
        self.type = event_type
        self.time = event_time if event_time is not None else time.time()


# ---------------------------------------------------------
# Chats
# ---------------------------------------------------------

class InitialChatEvent(BaseEvent):
    """Обнаружен чат при первом запросе."""
    def __init__(self, runner_tag: str, chat_obj: Union[ChatShortcut, Dict[str, Any]]):
        super().__init__(runner_tag, EventTypes.INITIAL_CHAT)

        if isinstance(chat_obj, dict):
            chat_obj = chat_shortcut_from_dict(chat_obj)

        self.chat: ChatShortcut = chat_obj


class ChatsListChangedEvent(BaseEvent):
    """Список чатов изменился"""
    def __init__(self, runner_tag: str):
        super().__init__(runner_tag, EventTypes.CHATS_LIST_CHANGED)


class LastChatMessageChangedEvent(BaseEvent):
    """Последнее сообщение в чате изменилось"""
    def __init__(self, runner_tag: str, chat_obj: Union[ChatShortcut, Dict[str, Any]]):
        super().__init__(runner_tag, EventTypes.LAST_CHAT_MESSAGE_CHANGED)

        if isinstance(chat_obj, dict):
            chat_obj = chat_shortcut_from_dict(chat_obj)

        self.chat: ChatShortcut = chat_obj


class NewMessageEvent(BaseEvent):
    """Новое сообщение в чате"""
    def __init__(self, runner_tag: str, message_obj: types.Message, stack: 'MessageEventsStack' = None):
        super().__init__(runner_tag, EventTypes.NEW_MESSAGE)
        self.message: types.Message = message_obj
        self.stack: 'MessageEventsStack' = stack


class MessageEventsStack:
    """Стек событий новых сообщений"""
    def __init__(self):
        self.__id = utils.random_tag()
        self.__stack: List[NewMessageEvent] = []

    def add_events(self, messages: List[NewMessageEvent]):
        self.__stack.extend(messages)

    def get_stack(self) -> List[NewMessageEvent]:
        return self.__stack

    def id(self) -> str:
        return self.__id


# ---------------------------------------------------------
# Orders
# ---------------------------------------------------------

class InitialOrderEvent(BaseEvent):
    def __init__(self, runner_tag: str, order_obj: OrderShortcut):
        super().__init__(runner_tag, EventTypes.INITIAL_ORDER)
        self.order: OrderShortcut = order_obj


class OrdersListChangedEvent(BaseEvent):
    def __init__(self, runner_tag: str, purchases: int, sales: int):
        super().__init__(runner_tag, EventTypes.ORDERS_LIST_CHANGED)
        self.purchases: int = purchases
        self.sales: int = sales


class NewOrderEvent(BaseEvent):
    def __init__(self, runner_tag: str, order_obj: OrderShortcut):
        super().__init__(runner_tag, EventTypes.NEW_ORDER)
        self.order: OrderShortcut = order_obj


class OrderStatusChangedEvent(BaseEvent):
    def __init__(self, runner_tag: str, order_obj: OrderShortcut):
        super().__init__(runner_tag, EventTypes.ORDER_STATUS_CHANGED)
        self.order: OrderShortcut = order_obj


# ---------------------------------------------------------
# Lots (если используются)
# ---------------------------------------------------------

class InitialLotEvent(BaseEvent):
    def __init__(self, runner_tag: str, lots_dict: Dict[str, Any]):
        super().__init__(runner_tag, EventTypes.INITIAL_LOT_EVENT)
        self.lots: Dict[str, Any] = lots_dict


class NewLotEvent(BaseEvent):
    def __init__(self, runner_tag: str, lot_data: Dict[str, Any]):
        super().__init__(runner_tag, EventTypes.NEW_LOT)
        self.lot: Dict[str, Any] = lot_data


class LotStatusChangedEvent(BaseEvent):
    def __init__(self, runner_tag: str, lot_data: Dict[str, Any], old_status: str):
        super().__init__(runner_tag, EventTypes.LOT_STATUS_CHANGED)
        self.lot: Dict[str, Any] = lot_data
        self.old_status: str = old_status
        self.new_status: str = lot_data.get("status", "UNKNOWN")


class LotRemovedEvent(BaseEvent):
    def __init__(self, runner_tag: str, lot_data: Dict[str, Any]):
        super().__init__(runner_tag, EventTypes.LOT_REMOVED)
        self.lot: Dict[str, Any] = lot_data
