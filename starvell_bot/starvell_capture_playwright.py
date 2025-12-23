# starvell_listener.py
# Starvell message listener (polling) — prints incoming/outgoing messages with chat id & debug info.
# Usage:
# 1) put your session value (just UUID) into session.txt (single line) OR set env var STARVELL_SESSION
# 2) python starvell_listener.py
#
# Требования: pip install requests

import requests
import time
import os
import json
from typing import Dict, List, Optional

BASE = "https://starvell.com"
API = BASE + "/api"

POLL_INTERVAL = 2.0  # seconds between polls per loop (tune if rate-limited)
SESSION_FILE = "session.txt"

DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (starvell-listener/1.0)",
    "Accept": "application/json, text/plain, */*",
    "Content-Type": "application/json"
}

def load_session() -> Optional[str]:
    v = os.environ.get("STARVELL_SESSION")
    if v:
        return v.strip()
    if os.path.exists(SESSION_FILE):
        with open(SESSION_FILE, "r", encoding="utf-8") as f:
            return f.read().strip()
    return None

class StarvellClient:
    def __init__(self, session_cookie: str, timeout: float = 10.0):
        self.s = requests.Session()
        self.s.headers.update(DEFAULT_HEADERS)
        self.timeout = timeout
        self.s.cookies.set("session", session_cookie, domain="starvell.com", path="/")
        self.user_id = None
        self.username = None

    def health_check(self) -> bool:
        try:
            r = self.s.get(API + "/health-check", timeout=self.timeout)
            return r.status_code == 200
        except Exception:
            return False

    def get_profile(self) -> Optional[dict]:
        """GET /api/users-profile (observed)"""
        try:
            r = self.s.get(API + "/users-profile", timeout=self.timeout)
            if r.status_code == 200:
                data = r.json()
                # This endpoint returns object with "user" and "unreadChatIds"
                if "user" in data:
                    self.user_id = data["user"].get("id")
                    self.username = data["user"].get("username")
                return data
            else:
                # debug print
                try:
                    print("[profile] status", r.status_code, r.json())
                except Exception:
                    print("[profile] status", r.status_code, r.text[:400])
                return None
        except Exception as e:
            print("get_profile err:", e)
            return None

    def get_messages(self, chat_id: str, limit: int = 100) -> List[dict]:
        """
        POST /api/messages/list
        Observed payload: {"chatId": "<id>", ...}
        Returns list of messages (newest/oldest order as server returns).
        """
        path = API + "/messages/list"
        payload = {"chatId": chat_id, "limit": limit}
        try:
            r = self.s.post(path, json=payload, timeout=self.timeout)
            if r.status_code == 200:
                js = r.json()
                # Usually returns list
                if isinstance(js, list):
                    return js
                # Or wrapper
                if isinstance(js, dict):
                    for k in ("items", "messages", "data"):
                        if k in js and isinstance(js[k], list):
                            return js[k]
                return []
            else:
                # debug
                # print("get_messages", r.status_code, r.text[:400])
                return []
        except Exception as e:
            # print("get_messages err:", e)
            return []

    def send_typing(self, chat_id: str) -> bool:
        path = API + "/chats/send-typing"
        payload = {"chatId": chat_id, "isTyping": True}
        try:
            r = self.s.post(path, json=payload, timeout=self.timeout)
            return r.status_code in (200,204)
        except Exception:
            return False

    def send_message(self, chat_id: str, content: str) -> Optional[dict]:
        path = API + "/messages/send"
        payload = {"chatId": chat_id, "content": content}
        try:
            r = self.s.post(path, json=payload, timeout=self.timeout)
            if r.status_code in (200,201):
                try:
                    js = r.json()
                    # return message object if present
                    if isinstance(js, dict):
                        for k in ("message","data","result"):
                            if k in js and isinstance(js[k], dict):
                                return js[k]
                        # maybe top-level message
                        if "id" in js and "content" in js:
                            return js
                    return js
                except Exception:
                    return None
            else:
                print("send_message failed", r.status_code, r.text[:400])
                return None
        except Exception as e:
            print("send_message err:", e)
            return None

# ---------- helper formatting & event handling ----------

def format_outgoing(sender_username: str, recipient_username: str, content: str, chat_id: str, msg_id: str):
    # You -> recipient
    print(f"👉 -> {recipient_username} | chat:{chat_id} msg:{msg_id} | {content}")

def format_incoming(sender_username: str, content: str, chat_id: str, msg_id: str):
    # sender -> You
    print(f"👈 {sender_username} -> | chat:{chat_id} msg:{msg_id} | {content}")

def debug_print_full(msg: dict):
    # prints raw for debug mode
    print("RAW MSG:", json.dumps(msg, ensure_ascii=False, indent=2))

# ---------- main listener logic ----------

def listener_loop(client: StarvellClient, poll_interval: float = POLL_INTERVAL, debug: bool = False):
    # initial profile
    prof = client.get_profile()
    if not prof or "user" not in prof:
        print("Failed to get user profile. Aborting.")
        return

    my_id = client.user_id
    my_username = client.username or "you"
    print(f"[OK] Logged in as {my_username} (id={my_id})")

    # start with unreadChatIds from profile if present
    unread = prof.get("unreadChatIds") or []
    # We'll also maintain discovered chats set (so we poll them)
    chats_to_poll = set(unread)

    # For robust behavior: poll root page to discover chats if user visits UI
    # but simplest: start with unreadChatIds and expand when we see messages with chatId
    last_seen_by_chat: Dict[str, set] = {}  # chat_id -> set(message_ids)

    # initialize last_seen by fetching current messages once
    for chat in list(chats_to_poll):
        msgs = client.get_messages(chat, limit=200)
        ids = [m.get("id") for m in msgs if m.get("id")]
        last_seen_by_chat[chat] = set(ids)

    print("[*] Listener started. Polling chats:", list(chats_to_poll))
    try:
        while True:
            # periodically refresh profile to catch new unreadChatIds
            prof = client.get_profile()
            if prof:
                for c in prof.get("unreadChatIds", []):
                    if c not in chats_to_poll:
                        print("[+] discovered unread chat:", c)
                        chats_to_poll.add(c)
                        # seed last_seen for new chat
                        msgs = client.get_messages(c, limit=200)
                        last_seen_by_chat[c] = set([m.get("id") for m in msgs if m.get("id")])

            # poll each chat
            for chat in list(chats_to_poll):
                msgs = client.get_messages(chat, limit=100)
                if not isinstance(msgs, list):
                    continue
                # server may return newest-first or oldest-first; we'll sort by createdAt if available
                try:
                    msgs_sorted = sorted(msgs, key=lambda x: x.get("createdAt") or "", reverse=False)
                except Exception:
                    msgs_sorted = msgs

                seen_ids = last_seen_by_chat.setdefault(chat, set())
                for m in msgs_sorted:
                    mid = m.get("id")
                    if not mid:
                        continue
                    if mid in seen_ids:
                        continue
                    # new message
                    seen_ids.add(mid)
                    author = m.get("author") or {}
                    author_id = m.get("authorId")
                    author_username = author.get("username") if isinstance(author, dict) else None
                    content = m.get("content") or ""
                    # if author is me -> outgoing
                    if author_id == my_id:
                        # need recipient nickname — can't always get from message; try to infer: message contains buyer/seller/admin fields
                        recipient_name = None
                        # try to find counterpart in message structure
                        if m.get("buyer") and isinstance(m.get("buyer"), dict):
                            recipient_name = m["buyer"].get("username")
                        if m.get("seller") and isinstance(m.get("seller"), dict):
                            recipient_name = m["seller"].get("username")
                        # fallback: 'recipient' unknown
                        if not recipient_name:
                            recipient_name = "<recipient?>"
                        format_outgoing(my_username, recipient_name, content, chat, mid)
                    else:
                        # incoming
                        sender_name = author_username or f"id:{author_id}"
                        format_incoming(sender_name, content, chat, mid)

                    if debug:
                        debug_print_full(m)

                # small sleep between chats to avoid hammering
                time.sleep(0.05)
            # main poll interval
            time.sleep(poll_interval)
    except KeyboardInterrupt:
        print("Listener stopped by user")

# ---------- CLI/demo usage ----------

if __name__ == "__main__":
    sess = load_session()
    if not sess:
        print("No session found. Put your session value in session.txt or set STARVELL_SESSION env var.")
        exit(1)

    client = StarvellClient(session_cookie=sess)
    if not client.health_check():
        print("Health check failed — API might be down or session invalid.")
        exit(1)

    # You can change poll interval or enable debug
    listener_loop(client, poll_interval=2.0, debug=False)
