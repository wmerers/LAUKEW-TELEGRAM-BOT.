"""Закрытая админ-панель. Доступна только пользователям из ADMIN_IDS;
для остальных все обработчики этого роутера молча пропускаются."""
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, Message

import texts
from database import crud
from filters import IsAdmin
from handlers.utils import show
from keyboards import inline as kb
from states import AddProject, EditText

router = Router()
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())

MAX_PHOTOS = 10


async def _panel_text() -> str:
    projects = await crud.count_projects()
    new_orders = await crud.count_orders("new")
    return (
        "✦ <b>Админ-панель</b>\n\n"
        f"Проектов: {projects}\n"
        f"Новых заявок: {new_orders}"
    )


@router.message(Command("admin"))
async def admin_command(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(await _panel_text(), reply_markup=kb.admin_menu())


@router.callback_query(F.data == "adm:home")
async def admin_home(cb: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await cb.answer()
    await show(cb, await _panel_text(), kb.admin_menu())


# ---------- Добавление проекта ----------
@router.callback_query(F.data == "adm:add")
async def add_start(cb: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(AddProject.category)
    await cb.answer()
    await show(cb, "✦ <b>Новый проект</b>\n\nВыберите раздел:", kb.admin_categories())


@router.callback_query(AddProject.category, F.data.startswith("adm:cat:"))
async def add_category(cb: CallbackQuery, state: FSMContext) -> None:
    await cb.answer()
    await state.update_data(category=cb.data.split(":")[2])
    await state.set_state(AddProject.title)
    await show(cb, "Название проекта (до 80 символов):", kb.admin_cancel())


@router.message(AddProject.title, F.text)
async def add_title(message: Message, state: FSMContext) -> None:
    title = message.text.strip()
    if not 1 <= len(title) <= 80:
        await message.answer("Название должно быть от 1 до 80 символов.")
        return
    await state.update_data(title=title)
    await state.set_state(AddProject.description)
    await message.answer("Описание проекта (до 700 символов):", reply_markup=kb.admin_cancel())


@router.message(AddProject.description, F.text)
async def add_description(message: Message, state: FSMContext) -> None:
    desc = message.text.strip()
    if not 1 <= len(desc) <= 700:
        await message.answer("Описание должно быть от 1 до 700 символов.")
        return
    await state.update_data(description=desc)
    await state.set_state(AddProject.link)
    skip = [InlineKeyboardButton(text="Пропустить", callback_data="adm:skiplink")]
    await message.answer(
        "Ссылка на проект (начинается с http:// или https://).\nМожно пропустить.",
        reply_markup=kb.admin_cancel(skip),
    )


async def _ask_photos(target: Message | CallbackQuery, state: FSMContext, link: str | None) -> None:
    await state.update_data(link=link, photos=[])
    await state.set_state(AddProject.photos)
    text = f"Отправьте фотографии проекта (до {MAX_PHOTOS}). Когда закончите — нажмите «Готово»."
    markup = kb.admin_cancel([InlineKeyboardButton(text="✅ Готово", callback_data="adm:done")])
    if isinstance(target, CallbackQuery):
        await show(target, text, markup)
    else:
        await target.answer(text, reply_markup=markup)


@router.callback_query(AddProject.link, F.data == "adm:skiplink")
async def skip_link(cb: CallbackQuery, state: FSMContext) -> None:
    await cb.answer()
    await _ask_photos(cb, state, None)


@router.message(AddProject.link, F.text)
async def add_link(message: Message, state: FSMContext) -> None:
    link = message.text.strip()
    if not link.startswith(("http://", "https://")) or len(link) > 300 or " " in link:
        await message.answer("Ссылка должна начинаться с http:// или https://. Попробуйте ещё раз.")
        return
    await _ask_photos(message, state, link)


@router.message(AddProject.photos, F.photo)
async def add_photo(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    photos: list[str] = data.get("photos", [])
    if len(photos) >= MAX_PHOTOS:
        await message.answer(f"Максимум {MAX_PHOTOS} фото. Нажмите «Готово».")
        return
    photos.append(message.photo[-1].file_id)
    await state.update_data(photos=photos)
    await message.answer(
        f"Фото принято: {len(photos)}/{MAX_PHOTOS}",
        reply_markup=kb.admin_cancel([InlineKeyboardButton(text="✅ Готово", callback_data="adm:done")]),
    )


@router.message(AddProject.photos)
async def photos_wrong_type(message: Message) -> None:
    await message.answer("Отправьте фото как изображение (не как файл) или нажмите «Готово».")


@router.message(AddProject.title)
@router.message(AddProject.description)
@router.message(AddProject.link)
async def wrong_input(message: Message) -> None:
    await message.answer("Пожалуйста, отправьте текст.")


@router.callback_query(AddProject.photos, F.data == "adm:done")
async def add_done(cb: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    photos = data.get("photos", [])
    if not photos:
        await cb.answer("Добавьте хотя бы одно фото", show_alert=True)
        return
    await cb.answer()
    await state.clear()
    project_id = await crud.add_project(
        category=data["category"],
        title=data["title"],
        description=data["description"],
        link=data.get("link"),
        file_ids=photos,
    )
    await show(
        cb,
        f"✅ Проект «{texts.e(data['title'])}» добавлен (№{project_id}).\n\n" + await _panel_text(),
        kb.admin_menu(),
    )


# ---------- Удаление проекта ----------
@router.callback_query(F.data == "adm:del")
async def delete_list(cb: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await cb.answer()
    projects = await crud.list_projects()
    if not projects:
        await show(cb, "Проектов пока нет.", kb.admin_back())
        return
    await show(cb, "✦ <b>Удаление проекта</b>\n\nВыберите проект:", kb.admin_projects_delete(projects))


@router.callback_query(F.data.startswith("adm:delask:"))
async def delete_ask(cb: CallbackQuery) -> None:
    await cb.answer()
    project = await crud.get_project(int(cb.data.split(":")[2]))
    if project is None:
        await show(cb, "Проект не найден.", kb.admin_back())
        return
    await show(
        cb,
        f"Удалить проект «{texts.e(project.title)}»?\nЭто действие нельзя отменить.",
        kb.admin_confirm_delete(project.id),
    )


@router.callback_query(F.data.startswith("adm:delyes:"))
async def delete_confirm(cb: CallbackQuery) -> None:
    await cb.answer()
    ok = await crud.delete_project(int(cb.data.split(":")[2]))
    prefix = "🗑 Проект удалён." if ok else "Проект уже удалён."
    await show(cb, f"{prefix}\n\n" + await _panel_text(), kb.admin_menu())


# ---------- Заявки ----------
@router.callback_query(F.data == "adm:orders")
async def orders_list(cb: CallbackQuery) -> None:
    await cb.answer()
    orders = await crud.list_orders(10)
    if not orders:
        await show(cb, "Заявок пока нет.", kb.admin_back())
        return
    await show(cb, "✦ <b>Последние заявки</b>", kb.admin_orders(orders))


@router.callback_query(F.data.startswith("adm:order:"))
async def order_view(cb: CallbackQuery) -> None:
    await cb.answer()
    order = await crud.get_order(int(cb.data.split(":")[2]))
    if order is None:
        await show(cb, "Заявка не найдена.", kb.admin_back())
        return
    text = (
        f"📥 <b>Заявка №{order.id}</b> — {texts.STATUS_LABELS.get(order.status, order.status)}\n\n"
        f"Имя: {texts.e(order.name)}\n"
        f"Контакт: {texts.e(order.contact)}\n"
        f"Услуга: {texts.e(order.service)}\n"
        f"Бюджет: {texts.e(order.budget) if order.budget else 'не указан'}\n"
        f"Дата: {order.created_at:%d.%m.%Y %H:%M} UTC\n"
        f"Пользователь: <a href=\"tg://user?id={order.user_id}\">профиль</a>"
        f"{' (@' + order.username + ')' if order.username else ''}\n\n"
        f"{texts.e(order.description)}"
    )
    await show(cb, text, kb.admin_order_view(order))


@router.callback_query(F.data.startswith("adm:odone:"))
async def order_done(cb: CallbackQuery) -> None:
    order_id = int(cb.data.split(":")[2])
    await crud.mark_order_done(order_id)
    await cb.answer("Отмечено")
    orders = await crud.list_orders(10)
    await show(cb, "✦ <b>Последние заявки</b>", kb.admin_orders(orders))


# ---------- Тексты разделов ----------
@router.callback_query(F.data == "adm:texts")
async def texts_menu(cb: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await cb.answer()
    await show(cb, "✦ <b>Тексты разделов</b>\n\nВыберите, что изменить:", kb.admin_texts())


@router.callback_query(F.data.startswith("adm:txt:"))
async def text_edit_start(cb: CallbackQuery, state: FSMContext) -> None:
    key = cb.data.split(":")[2]
    if key not in texts.TEXT_KEYS:
        await cb.answer()
        return
    await cb.answer()
    await state.set_state(EditText.value)
    await state.update_data(key=key)
    reset = [InlineKeyboardButton(text="Сбросить к стандартному", callback_data=f"adm:txtreset:{key}")]
    await show(
        cb,
        f"Отправьте новый текст для раздела «{texts.TEXT_KEYS[key]}».\n"
        "Форматирование Telegram (жирный, курсив, ссылки) сохранится.",
        kb.admin_cancel(reset),
    )


@router.message(EditText.value, F.text)
async def text_edit_save(message: Message, state: FSMContext) -> None:
    if len(message.text) > 3500:
        await message.answer("Слишком длинный текст (максимум 3500 символов).")
        return
    key = (await state.get_data())["key"]
    await crud.set_setting(key, message.html_text)
    await state.clear()
    await message.answer(f"✅ Текст раздела «{texts.TEXT_KEYS[key]}» обновлён.", reply_markup=kb.admin_menu())


@router.callback_query(F.data.startswith("adm:txtreset:"))
async def text_reset(cb: CallbackQuery, state: FSMContext) -> None:
    key = cb.data.split(":")[2]
    await crud.delete_setting(key)
    await state.clear()
    await cb.answer("Сброшено")
    await show(cb, "Текст возвращён к стандартному.\n\n" + await _panel_text(), kb.admin_menu())
