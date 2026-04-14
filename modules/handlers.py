"""
Обработчики бота с FSM для сценария диалога.

Сценарий:
1. Пользователь вводит эстетику → деконструкция + fusion
2. Выбор категории: Постер / Фото / Другое
3. Постер → выбор типа постера → описание объекта → промпт
4. Фото → выбор типа фото → описание объекта → промпт
5. Другое → описание что хочет → промпт (через GPT по вопросам)
"""

import logging
import os

from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery, BufferedInputFile, LinkPreviewOptions, InputMediaPhoto, FSInputFile
from aiogram.utils.keyboard import InlineKeyboardBuilder

from modules.aesthetic_analyzer import get_aesthetic_data, analyze_aesthetic
from modules.image_fetcher import fetch_aesthetic_image
from modules.fusion_picker import pick_fusion_aesthetic
from modules.prompt_scaffold_generator import generate_poster_prompt, generate_photo_prompt, generate_other_prompt
from modules.aesthetic_search import search_aesthetics, find_exact_match
from modules.layout_fixer import get_layout_variants, ru_to_en, en_to_ru

logger = logging.getLogger(__name__)

router = Router()


class AestheticFlow(StatesGroup):
    waiting_for_aesthetic = State()
    waiting_for_choice = State()
    waiting_for_category = State()       # постер / фото / другое
    waiting_for_subtype = State()        # тип постера или тип фото
    waiting_for_description = State()    # что изобразить
    waiting_for_result_type = State()    # для "другое" — свободный ввод


# ---------- /start ----------

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    welcome_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "welcome.jpg")
    caption = (
        "<b>Привет!</b>\n\n"
        "Я - Бот помощник по работе с эстетиками. "
        "Отправь мне название эстетики и я разложу её по четырем координатам, "
        "подберу fusion-пару и сгенерирую промпт на твой запрос.\n\n"
        'Работаю на основе <a href="https://aesthetics.fandom.com/wiki/Aesthetics_Wiki">Aesthetics Wiki</a>\n\n'
        'от <a href="https://t.me/excalibr03">ExCALiBR</a> '
        'для <a href="https://t.me/alkali666">Щёлочь®</a>'
    )
    if os.path.exists(welcome_path):
        photo = FSInputFile(welcome_path)
        await message.answer_photo(
            photo=photo,
            caption=caption,
            parse_mode="HTML",
        )
    else:
        await message.answer(
            caption,
            parse_mode="HTML",
            link_preview_options=LinkPreviewOptions(is_disabled=True),
        )
    await state.set_state(AestheticFlow.waiting_for_aesthetic)


# ---------- Шаг 1: получение названия эстетики ----------

@router.message(AestheticFlow.waiting_for_aesthetic)
async def handle_aesthetic(message: Message, state: FSMContext):
    aesthetic_name = message.text.strip()
    if not aesthetic_name:
        await message.answer("Пожалуйста, отправь название эстетики.")
        return

    await message.answer(f"🔍 Ищу эстетику: {aesthetic_name}...")

    variants = get_layout_variants(aesthetic_name)

    exact = None
    for variant in variants:
        exact = await find_exact_match(variant)
        if exact:
            break

    if exact:
        await process_aesthetic(message, state, exact)
        return

    suggestions = []
    for variant in variants:
        suggestions = await search_aesthetics(variant, limit=6)
        if suggestions:
            break

    if not suggestions:
        await message.answer(
            f"Не нашёл «{aesthetic_name}» на Aesthetics Wiki.\n"
            "Проверь написание (на английском) и попробуй ещё раз.\n\n"
            "Примеры: Frutiger Aero, Cyberpunk, Cottagecore, Y2K"
        )
        return

    if len(suggestions) == 1:
        await process_aesthetic(message, state, suggestions[0])
        return

    builder = InlineKeyboardBuilder()
    for name in suggestions:
        builder.button(text=name, callback_data=f"pick:{name}")
    builder.button(text="❌ Ничего из этого", callback_data="pick:__cancel__")
    builder.adjust(1)

    await message.answer(
        f"По запросу «{aesthetic_name}» нашлось несколько вариантов.\n"
        f"Какую эстетику ты имел(а) в виду?",
        reply_markup=builder.as_markup(),
    )
    await state.set_state(AestheticFlow.waiting_for_choice)


# ---------- Обработка выбора эстетики из кнопок ----------

@router.callback_query(AestheticFlow.waiting_for_choice, F.data.startswith("pick:"))
async def handle_choice(callback: CallbackQuery, state: FSMContext):
    chosen = callback.data.removeprefix("pick:")
    await callback.answer()

    if chosen == "__cancel__":
        await callback.message.answer("Хорошо, отправь название эстетики ещё раз.")
        await state.set_state(AestheticFlow.waiting_for_aesthetic)
        return

    await callback.message.answer(f"🔍 Анализирую эстетику: {chosen}...")
    await process_aesthetic(callback.message, state, chosen)


# ---------- Основная логика деконструкции ----------

async def process_aesthetic(message: Message, state: FSMContext, aesthetic_name: str):
    """Полный пайплайн: деконструкция → изображение → fusion → выбор категории."""

    data = await get_aesthetic_data(aesthetic_name)
    if data is None:
        await message.answer(
            f"Страница «{aesthetic_name}» найдена, но не удалось загрузить данные.\n"
            "Попробуй другую эстетику."
        )
        await state.set_state(AestheticFlow.waiting_for_aesthetic)
        return

    params = data["params"]

    fusion_name = pick_fusion_aesthetic(aesthetic_name)
    fusion_data = await get_aesthetic_data(fusion_name)

    if fusion_data:
        fusion_params = fusion_data["params"]
    else:
        fusion_params = analyze_aesthetic("", fusion_name)

    image_bytes = await fetch_aesthetic_image(data["images"])
    fusion_image_bytes = None
    if fusion_data:
        fusion_image_bytes = await fetch_aesthetic_image(fusion_data["images"])

    full_caption = (
        f"<b>Эстетика:</b> {aesthetic_name}\n"
        f"  ERA: {params['ERA']}\n"
        f"  MATERIAL: {params['MATERIAL']}\n"
        f"  MOOD: {params['MOOD']}\n"
        f"  TECH: {params['TECH']}\n\n"
        f"<b>Подходящая эстетика для fusion:</b> {fusion_name}\n"
        f"  ERA: {fusion_params['ERA']}\n"
        f"  MATERIAL: {fusion_params['MATERIAL']}\n"
        f"  MOOD: {fusion_params['MOOD']}\n"
        f"  TECH: {fusion_params['TECH']}"
    )

    # Отправляем альбомом
    if image_bytes and fusion_image_bytes:
        try:
            media_group = [
                InputMediaPhoto(
                    media=BufferedInputFile(image_bytes, filename="aesthetic.jpg"),
                    caption=full_caption,
                    parse_mode="HTML",
                ),
                InputMediaPhoto(
                    media=BufferedInputFile(fusion_image_bytes, filename="fusion.jpg"),
                ),
            ]
            await message.answer_media_group(media_group)
        except Exception as e:
            logger.warning(f"Не удалось отправить альбом: {e}")
            await message.answer(full_caption, parse_mode="HTML")
    elif image_bytes:
        try:
            photo = BufferedInputFile(image_bytes, filename="aesthetic.jpg")
            await message.answer_photo(photo, caption=full_caption, parse_mode="HTML")
        except Exception as e:
            await message.answer(full_caption, parse_mode="HTML")
    else:
        await message.answer(full_caption, parse_mode="HTML")

    # Сохраняем в FSM
    await state.update_data(
        aesthetic1=aesthetic_name,
        aesthetic2=fusion_name,
        params1=params,
        params2=fusion_params,
    )

    # Показываем выбор категории
    await _show_category_buttons(message)
    await state.set_state(AestheticFlow.waiting_for_category)


async def _show_category_buttons(message: Message):
    """Показывает кнопки выбора категории."""
    builder = InlineKeyboardBuilder()
    builder.button(text="🖼 Постер", callback_data="cat:poster")
    builder.button(text="📷 Фото", callback_data="cat:photo")
    builder.button(text="✨ Другое", callback_data="cat:other")
    builder.adjust(3)
    await message.answer(
        "<b>Что генерируем?</b>",
        reply_markup=builder.as_markup(),
        parse_mode="HTML",
    )


# ---------- Шаг 2: выбор категории ----------

@router.callback_query(AestheticFlow.waiting_for_category, F.data.startswith("cat:"))
async def handle_category(callback: CallbackQuery, state: FSMContext):
    category = callback.data.removeprefix("cat:")
    await callback.answer()
    await state.update_data(category=category)

    if category == "poster":
        builder = InlineKeyboardBuilder()
        builder.button(text="🎬 Кино", callback_data="sub:movie poster")
        builder.button(text="🎪 Фестиваль", callback_data="sub:festival poster")
        builder.button(text="📢 Пропаганда", callback_data="sub:propaganda poster")
        builder.button(text="📦 Реклама", callback_data="sub:advertising poster")
        builder.adjust(2)
        await callback.message.answer(
            "<b>Какой тип постера?</b>",
            reply_markup=builder.as_markup(),
            parse_mode="HTML",
        )
        await state.set_state(AestheticFlow.waiting_for_subtype)

    elif category == "photo":
        builder = InlineKeyboardBuilder()
        builder.button(text="👗 Фэшн", callback_data="sub:fashion photography")
        builder.button(text="📦 Коммерческое", callback_data="sub:commercial photography")
        builder.button(text="🎨 Арт", callback_data="sub:art photography")
        builder.button(text="🌀 Сюрреализм", callback_data="sub:surreal photography")
        builder.adjust(2)
        await callback.message.answer(
            "<b>Тип фотографии?</b>",
            reply_markup=builder.as_markup(),
            parse_mode="HTML",
        )
        await state.set_state(AestheticFlow.waiting_for_subtype)

    else:  # other
        await callback.message.answer(
            "<b>Что ты хочешь сгенерировать?</b>\n"
            "Опиши свободно (персонаж, сцена, интерьер, обложка и т.д.)",
            parse_mode="HTML",
        )
        await state.set_state(AestheticFlow.waiting_for_result_type)


# ---------- Шаг 3: выбор подтипа (постер/фото) ----------

@router.callback_query(AestheticFlow.waiting_for_subtype, F.data.startswith("sub:"))
async def handle_subtype(callback: CallbackQuery, state: FSMContext):
    subtype = callback.data.removeprefix("sub:")
    await callback.answer()
    await state.update_data(subtype=subtype)

    await callback.message.answer(
        "<b>Что должно быть изображено?</b>\n"
        "Опиши главный визуальный объект.",
        parse_mode="HTML",
    )
    await state.set_state(AestheticFlow.waiting_for_description)


# ---------- Шаг 4: описание объекта → генерация промпта ----------

@router.message(AestheticFlow.waiting_for_description)
async def handle_description(message: Message, state: FSMContext):
    description = message.text.strip()
    if not description:
        await message.answer("Опиши, что должно быть изображено.")
        return

    data = await state.get_data()
    category = data["category"]
    subtype = data["subtype"]
    a1 = data["aesthetic1"]
    a2 = data["aesthetic2"]
    p1 = data["params1"]
    p2 = data["params2"]

    await message.answer("⏳ Генерирую промпт...")

    if category == "poster":
        scaffold = generate_poster_prompt(a1, a2, p1, p2, subtype, description)
    else:
        scaffold = generate_photo_prompt(a1, a2, p1, p2, subtype, description)

    # Кнопки после промпта
    builder = InlineKeyboardBuilder()
    builder.button(text="🔄 Ещё промпт", callback_data="again")
    builder.button(text="🆕 Новая эстетика", callback_data="new_aesthetic")
    builder.adjust(2)

    response = (
        f"<b>Промпт</b> ({subtype}):\n\n"
        f"<code>{scaffold}</code>"
    )

    await message.answer(response, parse_mode="HTML", reply_markup=builder.as_markup())
    # Остаёмся — следующий текст = новое описание для того же типа


# ---------- Шаг 4 (альт): "Другое" — свободный ввод ----------

@router.message(AestheticFlow.waiting_for_result_type)
async def handle_other_type(message: Message, state: FSMContext):
    result_type = message.text.strip()
    if not result_type:
        await message.answer("Опиши, что хочешь сгенерировать.")
        return

    data = await state.get_data()
    a1 = data["aesthetic1"]
    a2 = data["aesthetic2"]
    p1 = data["params1"]
    p2 = data["params2"]

    await message.answer("⏳ Генерирую промпт...")

    scaffold = generate_other_prompt(a1, a2, p1, p2, result_type)

    # Кнопки после промпта
    builder = InlineKeyboardBuilder()
    builder.button(text="🔄 Ещё промпт", callback_data="again")
    builder.button(text="🆕 Новая эстетика", callback_data="new_aesthetic")
    builder.adjust(2)

    response = (
        f"<b>Промпт</b>:\n\n"
        f"<code>{scaffold}</code>"
    )

    await message.answer(response, parse_mode="HTML", reply_markup=builder.as_markup())
    # Остаёмся в том же состоянии


# ---------- Кнопка "Ещё промпт" — возврат к выбору категории ----------

@router.callback_query(F.data == "again")
async def handle_again(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await _show_category_buttons(callback.message)
    await state.set_state(AestheticFlow.waiting_for_category)


# ---------- Кнопка "Новая эстетика" ----------

@router.callback_query(F.data == "new_aesthetic")
async def handle_new_aesthetic(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.clear()
    await state.set_state(AestheticFlow.waiting_for_aesthetic)
    await callback.message.answer("Отправь название новой эстетики.")


# ---------- Fallback ----------

@router.message()
async def fallback(message: Message, state: FSMContext):
    await state.set_state(AestheticFlow.waiting_for_aesthetic)
    await message.answer(
        "Отправь название эстетики, чтобы начать.\n"
        "Например: Frutiger Aero, Cyberpunk, Cottagecore"
    )
