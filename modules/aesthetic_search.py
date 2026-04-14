"""
Модуль поиска эстетик через MediaWiki API (opensearch).
Не требует парсинга HTML, обходит Cloudflare.
"""

import logging
import aiohttp

logger = logging.getLogger(__name__)

WIKI_API = "https://aesthetics.fandom.com/api.php"


async def search_aesthetics(query: str, limit: int = 6) -> list[str]:
    """
    Ищет эстетики через opensearch API.
    Возвращает список названий (до limit штук).
    """
    params = {
        "action": "opensearch",
        "search": query,
        "limit": str(limit),
        "format": "json",
    }
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                WIKI_API, params=params, timeout=aiohttp.ClientTimeout(total=15)
            ) as resp:
                if resp.status != 200:
                    logger.warning(f"opensearch вернул {resp.status}")
                    return []
                data = await resp.json()
                titles = data[1] if len(data) > 1 else []
                return titles
    except Exception as e:
        logger.warning(f"Ошибка opensearch: {e}")
        return []


async def find_exact_match(query: str) -> str | None:
    """
    Проверяет, существует ли страница с таким названием.
    Возвращает каноническое название или None.
    """
    params = {
        "action": "query",
        "titles": query,
        "redirects": "1",
        "format": "json",
    }
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                WIKI_API, params=params, timeout=aiohttp.ClientTimeout(total=15)
            ) as resp:
                if resp.status != 200:
                    return None
                data = await resp.json()
                pages = data.get("query", {}).get("pages", {})
                for pid, info in pages.items():
                    if pid != "-1" and "missing" not in info:
                        return info["title"]
    except Exception as e:
        logger.warning(f"Ошибка проверки страницы: {e}")
    return None
