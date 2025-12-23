import aiohttp

async def fetch_chat_messages(session_cookie: str, chat_id: str, limit: int = 50) -> list[dict]:
    headers = {
        "accept": "*/*",
        "content-type": "application/json",
        "referer": "https://starvell.com/chat",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/138.0.0.0",
    }
    cookies = {"session": session_cookie}
    payload = {"chatId": chat_id, "limit": limit}
    timeout = aiohttp.ClientTimeout(total=20)
    url = "https://starvell.com/api/messages/list"

    async with aiohttp.ClientSession(headers=headers, cookies=cookies, timeout=timeout) as session:
        async with session.post(url, json=payload) as resp:
            resp.raise_for_status()
            data = await resp.json()
            if isinstance(data, list):
                return data
            return []
