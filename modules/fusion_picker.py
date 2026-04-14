"""
Модуль подбора совместимой эстетики для fusion.
Использует предопределённый граф совместимости + анализ параметров.
"""

import random

# Граф совместимости: эстетика → список совместимых эстетик
COMPATIBILITY_MAP: dict[str, list[str]] = {
    "Frutiger Aero": ["Y2K Futurism", "Glassmorphism", "Cleancore", "Vaporwave", "Aquacore"],
    "Vaporwave": ["Synthwave", "Frutiger Aero", "Dreamcore", "Webcore", "Liminal Space"],
    "Synthwave": ["Cyberpunk", "Vaporwave", "Retrowave", "Neon Noir", "Outrun"],
    "Cyberpunk": ["Synthwave", "Neon Noir", "Dark Futurism", "Techwear", "Biopunk"],
    "Cottagecore": ["Goblincore", "Grandmacore", "Dark Academia", "Fairycore", "Pastoral"],
    "Dark Academia": ["Light Academia", "Cottagecore", "Gothic", "Old Money", "Royalcore"],
    "Light Academia": ["Dark Academia", "Cottagecore", "Old Money", "Soft Girl", "Classicism"],
    "Gothic": ["Dark Academia", "Romantic Goth", "Victorian Goth", "Witchcore", "Vampirecore"],
    "Steampunk": ["Dieselpunk", "Clockpunk", "Victorian", "Gothic", "Atompunk"],
    "Solarpunk": ["Cottagecore", "Goblincore", "Afrofuturism", "Ecocore", "Forestpunk"],
    "Dreamcore": ["Weirdcore", "Liminal Space", "Vaporwave", "Surrealism", "Traumacore"],
    "Weirdcore": ["Dreamcore", "Liminal Space", "Cryptidcore", "Glitchcore", "Surrealism"],
    "Goblincore": ["Cottagecore", "Forestcore", "Witchcore", "Mushroomcore", "Crowcore"],
    "Fairycore": ["Cottagecore", "Angelcore", "Ethereal", "Forestcore", "Pastel"],
    "Brutalism": ["Dark Futurism", "Industrial", "Concrete", "Minimalism", "Sovietwave"],
    "Minimalism": ["Japandi", "Cleancore", "Scandinavian", "Brutalism", "Muji"],
    "Retrowave": ["Synthwave", "Outrun", "Neon Noir", "Vaporwave", "Frutiger Aero"],
    "Witchcore": ["Gothic", "Goblincore", "Dark Academia", "Forestcore", "Fairycore"],
    "Afrofuturism": ["Solarpunk", "Cyberpunk", "Tribal", "Cosmic", "Futurism"],
    "Castlecore": ["Medieval", "Royalcore", "Dark Academia", "Knightcore", "Gothic"],
    "Liminal Space": ["Dreamcore", "Weirdcore", "Backrooms", "Vaporwave", "Kenopsia"],
    "Y2K": ["Frutiger Aero", "Barbiecore", "McBling", "Cyber Y2K", "Spacecore"],
    "Grunge": ["Punk", "Indie", "90s", "Dark Academia", "Emo"],
    "Punk": ["Grunge", "Cyberpunk", "Steampunk", "Anarcho-Punk", "Post-Punk"],
    "Pastel Goth": ["Gothic", "Pastel", "Kawaii", "Creepy Cute", "Yami Kawaii"],
    "Kawaii": ["Pastel", "Decora", "Fairy Kei", "Sanriocore", "Pastel Goth"],
    "Forestcore": ["Cottagecore", "Goblincore", "Fairycore", "Witchcore", "Dark Forest"],
    "Nautical": ["Coastal Grandmother", "Sailorcore", "Mermaidcore", "Old Money", "Aquacore"],
    "Art Deco": ["Old Hollywood", "Gatsby", "Glamour", "Noir", "Roaring 20s"],
    "Sovietwave": ["Brutalism", "Retrofuturism", "Liminal Space", "Post-Soviet", "Atomicpunk"],
}

# Резервный список эстетик для случаев, когда нет совпадения в графе
FALLBACK_AESTHETICS = [
    "Vaporwave", "Cottagecore", "Cyberpunk", "Dark Academia",
    "Solarpunk", "Steampunk", "Gothic", "Minimalism",
    "Dreamcore", "Art Deco", "Brutalism", "Fairycore",
    "Synthwave", "Goblincore", "Afrofuturism", "Grunge",
    "Kawaii", "Forestcore", "Liminal Space", "Retrofuturism",
]


def pick_fusion_aesthetic(primary_name: str) -> str:
    """
    Подбирает совместимую эстетику для fusion.
    Сначала ищет в графе совместимости, потом — случайный fallback.
    """
    # Нормализуем имя для поиска в графе
    normalized = primary_name.strip()

    # Ищем точное или частичное совпадение
    for key, compatible in COMPATIBILITY_MAP.items():
        if key.lower() == normalized.lower():
            return random.choice(compatible)

    # Частичное совпадение
    for key, compatible in COMPATIBILITY_MAP.items():
        if key.lower() in normalized.lower() or normalized.lower() in key.lower():
            return random.choice(compatible)

    # Fallback: случайная эстетика, отличная от исходной
    candidates = [a for a in FALLBACK_AESTHETICS if a.lower() != normalized.lower()]
    return random.choice(candidates)
