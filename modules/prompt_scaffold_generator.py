"""
Генератор промптов: три ветки — poster, photo, other.

Poster и Photo используют фиксированные шаблоны с подстановкой параметров.
Other использует GPT для генерации через цепочку вопросов.
"""

import os
import logging
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
logger = logging.getLogger(__name__)

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY"),
)


def _translate_to_english(text: str) -> str:
    """Переводит текст на английский если он не на английском."""
    # Проверяем есть ли кириллица
    if not any('\u0400' <= c <= '\u04ff' for c in text):
        return text
    try:
        response = client.chat.completions.create(
            model="openai/gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Translate the following text to English. Return ONLY the translation, nothing else."},
                {"role": "user", "content": text},
            ],
            temperature=0.1,
            max_tokens=100,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        logger.error(f"Ошибка перевода: {e}")
        return text


def _mix_era(p1: dict, p2: dict) -> str:
    e1 = p1["ERA"]
    e2 = p2["ERA"]
    if e1.lower() == e2.lower():
        return e1
    return f"{e1} / {e2}"


def _mix_material(p1: dict, p2: dict) -> str:
    return f"{p1['MATERIAL']} / {p2['MATERIAL']}"


def _mix_mood(p1: dict, p2: dict) -> str:
    m1 = p1["MOOD"]
    m2 = p2["MOOD"]
    if m1.lower() == m2.lower():
        return m1
    return f"{m1} / {m2}"


def _mix_tech(p1: dict, p2: dict) -> str:
    t1 = p1["TECH"]
    t2 = p2["TECH"]
    if t1.lower() == t2.lower():
        return t1
    return f"{t1} / {t2}"


# ==================== POSTER ====================

def generate_poster_prompt(
    a1: str, a2: str, p1: dict, p2: dict,
    poster_type: str, main_object: str,
) -> str:
    main_object = _translate_to_english(main_object)
    era = _mix_era(p1, p2)
    material = _mix_material(p1, p2)
    mood = _mix_mood(p1, p2)
    tech = _mix_tech(p1, p2)

    return (
        f"Speculative graphic poster from an alternative world.\n"
        f"\n"
        f"Aesthetic fusion: {a1} x {a2}\n"
        f"ERA: {era}\n"
        f"MATERIAL: {material}\n"
        f"MOOD: {mood}\n"
        f"TECH: {tech}\n"
        f"Main visual object: {main_object}\n"
        f"\n"
        f"Poster style: strong graphic composition, experimental typography matching the {era} aesthetic, "
        f"materials visually reflecting {material} atmosphere expressing {mood}\n"
        f"\n"
        f"Poster type: {poster_type}\n"
        f"\n"
        f"Poster text:\n"
        f"center line:\n"
        f"Subtext:\n"
        f"Small details:\n"
        f"\n"
        f"speculative design artifact, clean poster layout, high detail"
    )


# ==================== PHOTO ====================

def generate_photo_prompt(
    a1: str, a2: str, p1: dict, p2: dict,
    photo_type: str, main_object: str,
) -> str:
    main_object = _translate_to_english(main_object)
    era = _mix_era(p1, p2)
    material = _mix_material(p1, p2)
    mood = _mix_mood(p1, p2)
    tech = _mix_tech(p1, p2)

    return (
        f"Speculative photography from an alternative world.\n"
        f"\n"
        f"Aesthetic fusion: {a1} x {a2}\n"
        f"ERA: {era}\n"
        f"MATERIAL: {material}\n"
        f"MOOD: {mood}\n"
        f"TECH: {tech}\n"
        f"\n"
        f"Main visual object: {main_object}\n"
        f"\n"
        f"Photography Style: Strong photographic composition, experimental photography in keeping with the aesthetics of the era, "
        f"materials {material} textures, expressing {mood}\n"
        f"\n"
        f"Type of photo: {photo_type}\n"
        f"\n"
        f"artifact of speculative concept, high detail"
    )


# ==================== OTHER (GPT) ====================

OTHER_SYSTEM_PROMPT = """Ты — промпт-инженер для нейросетей по генерации изображений.

Твоя задача: получить две эстетики с их деконструкцией (ERA, MATERIAL, MOOD, TECH) и запрос пользователя, и сгенерировать один готовый промпт для генерации изображения.

СТРОГИЕ ПРАВИЛА:
1. Токены расположены по важности — от большего к меньшему
2. ТОЛЬКО запятые как разделители, НИКАКИХ точек, кавычек, скобок, двоеточий, тире
3. Весь промпт на АНГЛИЙСКОМ языке
4. Промпт — это ОДИН абзац токенов через запятые
5. Смешивай параметры двух эстетик органично
6. Адаптируй под тип запроса

ЦЕПОЧКА ВОПРОСОВ (для персонажа/модели):
ЧТО? (тип: cinematic still, fashion photo)
КАКОЕ? (характер: in motion, editorial, candid)
КТО? (субъект: model, figure, dancer)
КАК ВЫГЛЯДИТ? (черты лица, цвет глаз, волосы, кожа)
ЧТО ДЕЛАЕТ? (действие)
КАК? (манера)
ГДЕ? (локация)
КАК ВЫГЛЯДИТ МЕСТО? (детали)
В ЧЕМ? (одежда)
В КАКОМ? (детали одежды)
СВЕТ? (освещение)
ЦВЕТ? (палитра)
НАСТРОЕНИЕ? (из MOOD эстетик)
ЭСТЕТИКА? (fusion: A x B)

Для сцены/пейзажа — убери КТО/ЧТО ДЕЛАЕТ/В ЧЕМ.
Для интерьера — убери КТО/ЧТО ДЕЛАЕТ.

ПРИМЕР:
photo, in motion, albino model, with large grey eyes and long straight pink hair, dancing, strangely, in concrete catholic church, with peeling walls, white chiffon dress, with translucent layers, twilight, deep blue and pink and black, depressive, Dreamcore x Weirdcore

Верни ТОЛЬКО промпт. Никаких пояснений."""


def generate_other_prompt(
    a1: str, a2: str, p1: dict, p2: dict,
    user_request: str,
) -> str:
    user_message = (
        f"Запрос пользователя: {user_request}\n\n"
        f"Эстетика 1: {a1}\n"
        f"  ERA: {p1['ERA']}\n"
        f"  MATERIAL: {p1['MATERIAL']}\n"
        f"  MOOD: {p1['MOOD']}\n"
        f"  TECH: {p1['TECH']}\n\n"
        f"Эстетика 2 (fusion): {a2}\n"
        f"  ERA: {p2['ERA']}\n"
        f"  MATERIAL: {p2['MATERIAL']}\n"
        f"  MOOD: {p2['MOOD']}\n"
        f"  TECH: {p2['TECH']}\n\n"
        f"Сгенерируй промпт для генерации изображения."
    )

    try:
        response = client.chat.completions.create(
            model="openai/gpt-4o-mini",
            messages=[
                {"role": "system", "content": OTHER_SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
            temperature=0.9,
            max_tokens=300,
        )
        result = response.choices[0].message.content.strip()
        result = result.strip('"\'')
        result = result.rstrip('.')
        return result
    except Exception as e:
        logger.error(f"Ошибка GPT: {e}")
        era = p1["ERA"].lower()
        material = p1["MATERIAL"].lower().split("/")[0].strip()
        mood = p1["MOOD"].lower()
        return (
            f"{user_request}, {era} setting, {material} surfaces, "
            f"{mood} atmosphere, {a1} x {a2}"
        )
