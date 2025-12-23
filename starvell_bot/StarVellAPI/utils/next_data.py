import aiohttp
import asyncio
import json
import logging

logger = logging.getLogger("StarVellAPI.utils.next_data")

# Кэш build_id чтобы не запрашивать каждый раз
_BUILD_ID_CACHE = None


async def get_build_id(session_cookie: str) -> str:
    """
    Возвращает build_id, необходимый для Next.js запросов StarVell.
    """
    global _BUILD_ID_CACHE
    if _BUILD_ID_CACHE:
        return _BUILD_ID_CACHE

    url = "https://starvell.com/"
    headers = {
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }
    cookies = {
        "session": session_cookie,
        "starvell.theme": "dark",
        "starvell.time_zone": "Europe/Moscow",
        "starvell.my_games": "1,10,11",
    }

    timeout = aiohttp.ClientTimeout(total=20)

    try:
        async with aiohttp.ClientSession(headers=headers, cookies=cookies, timeout=timeout) as session:
            async with session.get(url) as resp:
                html = await resp.text()
                start = html.find('"buildId":"')
                if start == -1:
                    logger.warning("Не найден buildId в HTML StarVell")
                    raise RuntimeError("buildId not found")

                start += len('"buildId":"')
                end = html.find('"', start)
                _BUILD_ID_CACHE = html[start:end]
                logger.info(f"🔧 Получен build_id: {_BUILD_ID_CACHE}")
                return _BUILD_ID_CACHE
    except Exception as e:
        logger.error(f"Ошибка при получении build_id: {e}", exc_info=True)
        raise


def reset_build_id():
    """Сбрасывает кэш build_id (если сервер отдал 404)."""
    global _BUILD_ID_CACHE
    _BUILD_ID_CACHE = None
    logger.info("♻️ build_id сброшен")


# 🔧 Тест локально
if __name__ == "__main__":
    async def _test():
        test_cookie = input("Введи session_id: ").strip()
        print(await get_build_id(test_cookie))
    asyncio.run(_test())
