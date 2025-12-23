# -*- coding: utf-8 -*-
"""
StarVellAPI common types (2025)

Цель:
- быть совместимым с импортами:
  from .types import User, Message, Order, Product, Chat
- безопасно собирать объекты из API-ответов (dict)
- не ломать Runner/Cardinal

Важное:
- Message НЕ принимает dict напрямую в __init__.
  Используй Message.from_api_dict(...)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone


# ---------------------------------------------------------
# Helpers
# ---------------------------------------------------------

def _parse_dt(value: Any) -> Optional[datetime]:
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    try:
        # API часто отдаёт ISO строку с Z
        s = str(value)
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        return datetime.fromisoformat(s)
    except Exception:
        return None


# ---------------------------------------------------------
# USER
# ---------------------------------------------------------

@dataclass
class User:
    id: int
    username: str
    email: Optional[str] = None
    avatar: Optional[str] = None
    roles: List[str] = field(default_factory=list)
    rating: Optional[float] = None
    is_verified: Optional[bool] = None
    created_at: Optional[datetime] = None
    raw: Optional[Dict[str, Any]] = None

    @classmethod
    def from_api_dict(cls, data: Dict[str, Any]) -> "User":
        if not isinstance(data, dict):
            # минимальный фоллбек
            return cls(id=0, username=str(data))
        return cls(
            id=int(data.get("id", 0) or 0),
            username=str(data.get("username", "") or ""),
            email=data.get("email"),
            avatar=data.get("avatar"),
            roles=list(data.get("roles") or []),
            rating=data.get("rating"),
            is_verified=data.get("isKycVerified") if "isKycVerified" in data else data.get("is_verified"),
            created_at=_parse_dt(data.get("createdAt") or data.get("created_at")),
            raw=data,
        )


# ---------------------------------------------------------
# PRODUCT (минимально, чтобы импорты не падали)
# ---------------------------------------------------------

@dataclass
class Product:
    id: Optional[int] = None
    title: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    currency: Optional[str] = None
    game_type: Optional[str] = None
    product_type: Optional[str] = None
    seller: Optional[User] = None
    is_active: Optional[bool] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    raw: Optional[Dict[str, Any]] = None

    @classmethod
    def from_api_dict(cls, data: Dict[str, Any]) -> "Product":
        if not isinstance(data, dict):
            return cls(raw=None)
        seller = data.get("seller") or {}
        return cls(
            id=data.get("id"),
            title=data.get("title") or data.get("name"),
            description=data.get("description"),
            price=data.get("price"),
            currency=(data.get("currency") or data.get("currencyCode")),
            game_type=(data.get("gameType") or data.get("game_type")),
            product_type=(data.get("productType") or data.get("product_type")),
            seller=User.from_api_dict(seller) if seller else None,
            is_active=data.get("isActive") if "isActive" in data else data.get("is_active"),
            created_at=_parse_dt(data.get("createdAt") or data.get("created_at")),
            updated_at=_parse_dt(data.get("updatedAt") or data.get("updated_at")),
            raw=data,
        )


# ---------------------------------------------------------
# MESSAGE
# ---------------------------------------------------------

@dataclass
class Message:
    id: str
    content: str
    chat_id: str
    created_at: Optional[datetime] = None

    # автор как объект, но Cardinal умеет и строку обработать
    author: Optional[User] = None
    author_id: Optional[int] = None
    author_username: Optional[str] = None

    type: str = "DEFAULT"
    is_system: bool = False
    images: List[Any] = field(default_factory=list)
    metadata: Optional[Dict[str, Any]] = None
    raw: Optional[Dict[str, Any]] = None

    @classmethod
    def from_api_dict(cls, data: Dict[str, Any], chat_id: Optional[str] = None) -> "Message":
        if not isinstance(data, dict):
            # крайний фоллбек
            return cls(id=str(data), content="", chat_id=str(chat_id or "unknown"))

        author_block = data.get("author") or {}
        author_id = data.get("authorId") or author_block.get("id")
        author_username = author_block.get("username")

        author_obj = None
        if author_block:
            author_obj = User.from_api_dict(author_block)
        elif author_id or author_username:
            author_obj = User(id=int(author_id or 0), username=str(author_username or ""))

        m_type = str(data.get("type") or "DEFAULT")
        is_system = (m_type.upper() == "NOTIFICATION")

        return cls(
            id=str(data.get("id") or ""),
            content=str(data.get("content") or ""),
            chat_id=str(chat_id or data.get("chatId") or data.get("chat_id") or "unknown"),
            created_at=_parse_dt(data.get("createdAt") or data.get("created_at")),
            author=author_obj,
            author_id=int(author_id) if author_id is not None else None,
            author_username=str(author_username) if author_username else None,
            type=m_type,
            is_system=is_system,
            images=list(data.get("images") or []),
            metadata=data.get("metadata"),
            raw=data,
        )


# ---------------------------------------------------------
# CHAT (минимальный)
# ---------------------------------------------------------

@dataclass
class Chat:
    id: str
    participants: List[User] = field(default_factory=list)
    unread_count: int = 0
    last_message: Optional[Message] = None
    raw: Optional[Dict[str, Any]] = None

    @classmethod
    def from_api_dict(cls, data: Dict[str, Any]) -> "Chat":
        if not isinstance(data, dict):
            return cls(id=str(data))
        participants = [User.from_api_dict(p) for p in (data.get("participants") or [])]
        last = data.get("lastMessage")
        last_msg = Message.from_api_dict(last, chat_id=str(data.get("id") or data.get("chatId") or "")) if last else None
        return cls(
            id=str(data.get("id") or data.get("chatId") or ""),
            participants=participants,
            unread_count=int(data.get("unreadMessageCount") or 0),
            last_message=last_msg,
            raw=data,
        )


# ---------------------------------------------------------
# ORDER (минимальный, чтобы не падали импорты/плагины)
# ---------------------------------------------------------

@dataclass
class Order:
    id: str
    description: Optional[str] = None
    price: Optional[float] = None
    currency: Optional[str] = None
    buyer: Optional[User] = None
    seller: Optional[User] = None
    status: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    raw: Optional[Dict[str, Any]] = None

    @classmethod
    def from_api_dict(cls, data: Dict[str, Any]) -> "Order":
        if not isinstance(data, dict):
            return cls(id=str(data))
        buyer = data.get("buyer") or {}
        seller = data.get("seller") or {}
        return cls(
            id=str(data.get("id") or ""),
            description=data.get("description"),
            price=data.get("price"),
            currency=data.get("currency"),
            buyer=User.from_api_dict(buyer) if buyer else None,
            seller=User.from_api_dict(seller) if seller else None,
            status=data.get("status"),
            created_at=_parse_dt(data.get("createdAt")),
            updated_at=_parse_dt(data.get("updatedAt")),
            raw=data,
        )
