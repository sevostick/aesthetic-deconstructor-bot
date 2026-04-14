"""
Модуль получения изображений эстетики.
"""

import aiohttp
import random
import logging

logger = logging.getLogger(__name__)


async def fetch_aesthetic_image(images: list[str]) -> bytes | None:
    """
    Скачивает одно случайное изображение из списка URL.
    Возвращает байты изображения или None.
    """
    if not images:
        logger.warning("Список изображений пуст")
        return None

    candidates = images[:10]
    random.shuffle(candidates)

    async with aiohttp.ClientSession() as session:
        for url in candidates[:5]:
            try:
                async with session.get(
                    url,
                    timeout=aiohttp.ClientTimeout(total=15),
                    headers={
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    },
                ) as resp:
                    if resp.status == 200:
                        data = await resp.read()
                        if len(data) > 5000:
                            logger.info(f"Скачано изображение: {len(data)} байт")
                            return data
                    else:
                        logger.warning(f"Изображение {url}: статус {resp.status}")
            except Exception as e:
                logger.warning(f"Ошибка скачивания {url}: {e}")
                continue
    logger.warning("Не удалось скачать ни одно изображение")
    return None
