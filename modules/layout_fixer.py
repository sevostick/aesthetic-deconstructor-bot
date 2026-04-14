"""
Автоисправление раскладки клавиатуры RU ↔ EN.
Если пользователь набрал 'gjcnth' вместо 'постер' или наоборот.
"""

# Маппинг символов: русская клавиша → английская клавиша
RU_TO_EN = dict(zip(
    "йцукенгшщзхъфывапролджэячсмитьбю.ЙЦУКЕНГШЩЗХЪФЫВАПРОЛДЖЭЯЧСМИТЬБЮ,",
    "qwertyuiop[]asdfghjkl;'zxcvbnm,./QWERTYUIOP{}ASDFGHJKL:\"ZXCVBNM<>?",
))

EN_TO_RU = dict(zip(
    "qwertyuiop[]asdfghjkl;'zxcvbnm,./QWERTYUIOP{}ASDFGHJKL:\"ZXCVBNM<>?",
    "йцукенгшщзхъфывапролджэячсмитьбю.ЙЦУКЕНГШЩЗХЪФЫВАПРОЛДЖЭЯЧСМИТЬБЮ,",
))


def ru_to_en(text: str) -> str:
    """Конвертирует текст, набранный в русской раскладке, в английскую."""
    return "".join(RU_TO_EN.get(ch, ch) for ch in text)


def en_to_ru(text: str) -> str:
    """Конвертирует текст, набранный в английской раскладке, в русскую."""
    return "".join(EN_TO_RU.get(ch, ch) for ch in text)


def is_wrong_layout(text: str) -> bool:
    """
    Проверяет, похоже ли что текст набран в неправильной раскладке.
    Если текст на русском содержит только латинские буквы — возможно это русский в EN раскладке.
    Если текст содержит только кириллицу но не похож на слово — возможно это EN в RU раскладке.
    """
    stripped = text.strip()
    if not stripped:
        return False

    # Считаем типы символов
    latin = sum(1 for ch in stripped if ch.isalpha() and ch.isascii())
    cyrillic = sum(1 for ch in stripped if ch.isalpha() and not ch.isascii())

    # Если всё латиница или всё кириллица — может быть неправильная раскладка
    # Но нужно проверять контекст
    return True  # Всегда пробуем оба варианта, проверка на уровне вызова


def get_layout_variants(text: str) -> list[str]:
    """
    Возвращает список вариантов текста с учётом раскладки.
    [оригинал, ru→en, en→ru] — без дубликатов.
    """
    variants = [text]

    converted_to_en = ru_to_en(text)
    if converted_to_en != text:
        variants.append(converted_to_en)

    converted_to_ru = en_to_ru(text)
    if converted_to_ru != text:
        variants.append(converted_to_ru)

    return variants
