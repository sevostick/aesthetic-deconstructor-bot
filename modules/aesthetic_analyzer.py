"""
Модуль анализа эстетик.
Загружает текст и изображения со страницы Aesthetics Wiki,
деконструирует эстетику по 4 параметрам через GPT.
"""

import os
import json
import logging
import aiohttp
from bs4 import BeautifulSoup
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

WIKI_API = "https://aesthetics.fandom.com/api.php"

gpt_client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY"),
)

# Системный промпт для деконструкции эстетик
DECONSTRUCT_SYSTEM = """Ты — эксперт по визуальным эстетикам и субкультурам.

Твоя задача: разложить эстетику строго по 4 параметрам на основе текста из Aesthetics Wiki.

ПАРАМЕТРЫ:
1. ERA — хронологическая эпоха или исторический источник визуального кода
2. MATERIAL — материалы, поверхности, текстуры, светоотражение (2-3 ключевых через " / ")
3. MOOD — настроение, атмосфера, эмоциональный вектор (1-2 слова через " / ")
4. TECH — уровень технологичности среды (одно слово или короткая фраза)

ПРИМЕРЫ ДЕКОНСТРУКЦИИ:

Frutiger Aero:
  ERA: 2000s Internet Optimism
  MATERIAL: Glass / Water / Gloss
  MOOD: Optimistic
  TECH: High

Castlecore:
  ERA: Medieval
  MATERIAL: Stone / Candle / Fabric
  MOOD: Romantic / Mystical
  TECH: Low

Cyberpunk:
  ERA: Future
  MATERIAL: Neon / Chrome / Rain
  MOOD: Dystopian
  TECH: Extreme

Webcore:
  ERA: Early Internet (1995-2005)
  MATERIAL: Plastic UI / Gradients / HTML textures
  MOOD: Curious / Experimental
  TECH: Medium

Glassmorphism:
  ERA: Modern UI (2018-Now)
  MATERIAL: Glass / Blur / Light / Transparency
  MOOD: Clean / Futuristic
  TECH: High

Synthwave:
  ERA: Retro Future (1980s vision)
  MATERIAL: Neon / Grid / Sunset gradients
  MOOD: Nostalgic / Epic
  TECH: Medium

Biopunk:
  ERA: Future Bio Tech
  MATERIAL: Flesh / Organic tissue / Wet lab surfaces
  MOOD: Uneasy / Experimental
  TECH: Extreme

Dreamcore:
  ERA: Undefined / Dream time
  MATERIAL: Fog / Soft light / Empty rooms
  MOOD: Surreal / Childlike / Strange
  TECH: Low

Liminal Space:
  ERA: Late night modernity
  MATERIAL: Carpet / Fluorescent light / Concrete
  MOOD: Empty / Unsettling
  TECH: Low

Solarpunk:
  ERA: Near Future
  MATERIAL: Plants / Solar panels / Wood / Glass
  MOOD: Hopeful / Sustainable
  TECH: Medium

Forestcore:
  ERA: Timeless nature
  MATERIAL: Moss / Wood / Leaves / Soil
  MOOD: Calm / Magical
  TECH: Very Low

Medievalcore:
  ERA: Middle Ages
  MATERIAL: Stone / Iron armor
  MOOD: Noble / Historic
  TECH: Low

Dark Academia:
  ERA: 19th-Early 20th century academia
  MATERIAL: Paper / Leather / Wood
  MOOD: Intellectual / Melancholic
  TECH: Low

Bauhaus:
  ERA: 1920-1930
  MATERIAL: Steel / Primary colors / Geometric shapes
  MOOD: Rational / Functional
  TECH: Medium

ПРАВИЛА:
- Отвечай ТОЛЬКО в формате JSON: {"ERA": "...", "MATERIAL": "...", "MOOD": "...", "TECH": "..."}
- Значения должны быть краткими и визуально-конкретными
- MATERIAL — через " / ", 2-4 ключевых материала/текстуры
- MOOD — 1-2 слова через " / "
- TECH — одно слово или короткая фраза (Very Low, Low, Medium, High, Extreme)
- Никаких пояснений, только JSON"""


async def _fetch_page_content(page_title: str) -> dict | None:
    """Загружает контент страницы через parse API."""
    params = {
        "action": "parse",
        "page": page_title,
        "prop": "text|images",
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
                if "parse" not in data:
                    return None
                return data["parse"]
    except Exception as e:
        logger.warning(f"Ошибка загрузки страницы {page_title}: {e}")
        return None


async def _get_image_urls(image_names: list[str]) -> list[str]:
    """Получает URL изображений через imageinfo API."""
    if not image_names:
        return []
    titles = "|".join(f"File:{name}" for name in image_names[:10])
    params = {
        "action": "query",
        "titles": titles,
        "prop": "imageinfo",
        "iiprop": "url|size",
        "format": "json",
    }
    urls = []
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                WIKI_API, params=params, timeout=aiohttp.ClientTimeout(total=15)
            ) as resp:
                if resp.status != 200:
                    return urls
                data = await resp.json()
                pages = data.get("query", {}).get("pages", {})
                for pid, info in pages.items():
                    ii = info.get("imageinfo", [])
                    if ii:
                        img_url = ii[0].get("url", "")
                        width = ii[0].get("width", 0)
                        if img_url and width > 100:
                            urls.append(img_url)
    except Exception as e:
        logger.warning(f"Ошибка получения URL изображений: {e}")
    return urls


def _extract_text_from_html(html: str) -> str:
    """Извлекает текст из HTML контента страницы."""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup.find_all(["script", "style", "table", "nav"]):
        tag.decompose()
    return soup.get_text(separator="\n", strip=True)


def analyze_aesthetic(text: str, aesthetic_name: str = "") -> dict[str, str]:
    """Деконструирует эстетику по 4 параметрам через GPT."""
    # Ограничиваем текст для GPT
    wiki_excerpt = text[:2000]

    user_msg = (
        f"Эстетика: {aesthetic_name}\n\n"
        f"Текст из Aesthetics Wiki:\n{wiki_excerpt}\n\n"
        f"Разложи эту эстетику по 4 параметрам (ERA, MATERIAL, MOOD, TECH)."
    )

    try:
        response = gpt_client.chat.completions.create(
            model="openai/gpt-4o-mini",
            messages=[
                {"role": "system", "content": DECONSTRUCT_SYSTEM},
                {"role": "user", "content": user_msg},
            ],
            temperature=0.3,
            max_tokens=150,
        )
        raw = response.choices[0].message.content.strip()
        # Парсим JSON из ответа
        # Убираем markdown обёртку если есть
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
        result = json.loads(raw)
        # Проверяем что все 4 ключа есть
        for key in ("ERA", "MATERIAL", "MOOD", "TECH"):
            if key not in result:
                raise ValueError(f"Missing key: {key}")
        return result
    except Exception as e:
        logger.error(f"Ошибка GPT деконструкции: {e}")
        # Fallback на базовые значения
        return _fallback_analyze(text, aesthetic_name)


def _fallback_analyze(text: str, aesthetic_name: str = "") -> dict[str, str]:
    """Запасной анализ если GPT недоступен."""
    return {
        "ERA": "Contemporary",
        "MATERIAL": "Mixed",
        "MOOD": "Neutral",
        "TECH": "Medium",
    }


async def get_aesthetic_data(aesthetic_name: str) -> dict | None:
    """
    Полный пайплайн: загрузка через API → парсинг → деконструкция через GPT.
    Возвращает dict с ключами: name, params, images, wiki_text.
    """
    parsed = await _fetch_page_content(aesthetic_name)
    if parsed is None:
        return None

    html = parsed.get("text", {}).get("*", "")
    if not html:
        return None

    text = _extract_text_from_html(html)
    params = analyze_aesthetic(text, aesthetic_name)

    # Получаем URL изображений
    image_names = parsed.get("images", [])
    filtered = [
        name for name in image_names
        if not any(skip in name.lower() for skip in ["icon", "avatar", "wiki", "favicon", "logo"])
    ]
    image_urls = await _get_image_urls(filtered)

    return {
        "name": aesthetic_name,
        "params": params,
        "images": image_urls,
        "wiki_text": text[:3000],
    }
