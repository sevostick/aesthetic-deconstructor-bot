# Aesthetic Deconstructor Bot

Telegram-бот для деконструкции эстетик по 4 параметрам (ERA, MATERIAL, MOOD, TECH), подбора fusion-пары и генерации уникальных трафаретов промптов.

## Установка

```bash
# Клонировать репозиторий и перейти в папку
cd "щ эстет"

# Создать виртуальное окружение
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Установить зависимости
pip install -r requirements.txt
```

## Настройка

1. Создать файл `.env` на основе `.env.example`:
```bash
copy .env.example .env
```

2. Получить токен бота у [@BotFather](https://t.me/BotFather) и вписать в `.env`:
```
TELEGRAM_BOT_TOKEN=123456:ABC-DEF...
```

## Запуск

```bash
python bot.py
```

## Использование

1. Отправить боту `/start`
2. Написать название эстетики (на английском): `Frutiger Aero`, `Cyberpunk`, `Cottagecore`
3. Бот выдаст деконструкцию, изображение и fusion-пару
4. Ответить типом результата: `постер`, `сцена`, `персонаж`, `интерьер`, `обложка`
5. Получить уникальный трафарет промпта с заглушками `[ERA]`, `[MATERIAL]`, `[MOOD]`, `[TECH]`

## Структура проекта

```
├── bot.py                  # Точка входа
├── .env.example            # Шаблон переменных окружения
├── requirements.txt        # Зависимости
├── README.md
└── modules/
    ├── __init__.py
    ├── aesthetic_analyzer.py    # Парсинг вики + анализ по 4 параметрам
    ├── image_fetcher.py         # Загрузка изображений
    ├── fusion_picker.py         # Подбор совместимой эстетики
    ├── prompt_scaffold_generator.py  # Генерация уникальных трафаретов
    └── handlers.py              # FSM-обработчики бота
```

## Источник данных

[Aesthetics Wiki](https://aesthetics.fandom.com/wiki/Aesthetics_Wiki)
