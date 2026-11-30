from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InputMediaPhoto, Message

import texts
from config import Config
from database import crud
from handlers.utils import show
from keyboards import inline as kb

router = Router()


def _tg_url(value: str) -> str:
    value = value.strip()
    if value.startswith("http"):
        return value
    return "https://t.me/" + value.removeprefix("@").removeprefix("t.me/")


def _ig_url(value: str) -> str:
    value = value.strip()
    if value.startswith("http"):
        return value
    return "https://instagram.com/" + value.removeprefix("@")


@router.message(CommandStart())
async def start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(texts.WELCOME, reply_markup=kb.main_menu())


@router.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Действие отменено.", reply_markup=kb.main_menu())


@router.callback_query(F.data == "noop")
async def noop(cb: CallbackQuery) -> None:
    await cb.answer()


@router.callback_query(F.data == "menu:main")
async def main_menu(cb: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await cb.answer()
    await show(cb, texts.WELCOME, kb.main_menu())


# ---------- Списки проектов ----------
async def _show_list(cb: CallbackQuery, cat: str, page: int) -> None:
    projects = await crud.list_projects(cat)
    title = texts.CATEGORY_TITLES.get(cat, "Портфолио")
    if not projects:
        await show(cb, f"✦ <b>{title}</b>\n\n{texts.EMPTY_SECTION}", kb.with_order())
        return
    await show(cb, f"✦ <b>{title}</b>\n\nВыберите проект:", kb.projects_list(projects, cat, page))


@router.callback_query(F.data.in_({"menu:portfolio", "menu:web", "menu:market"}))
async def open_section(cb: CallbackQuery) -> None:
    await cb.answer()
    cat = {"menu:portfolio": "all", "menu:web": "web", "menu:market": "market"}[cb.data]
    await _show_list(cb, cat, 0)


@router.callback_query(F.data.startswith("list:"))
async def open_page(cb: CallbackQuery) -> None:
    await cb.answer()
    _, cat, page = cb.data.split(":")
    await _show_list(cb, cat, int(page))


@router.callback_query(F.data.startswith("proj:"))
async def open_project(cb: CallbackQuery) -> None:
    _, pid, cat = cb.data.split(":")
    project = await crud.get_project(int(pid))
    if project is None:
        await cb.answer("Проект не найден", show_alert=True)
        return
    await cb.answer()

    label = texts.CATEGORIES.get(project.category, "")
    text = (
        f"✦ <b>{texts.e(project.title)}</b>\n"
        f"<i>{label}</i>\n\n"
        f"{texts.e(project.description)}"
    )
    markup = kb.project_view(project, cat)
    photos = [p.file_id for p in project.photos]

    if len(photos) == 1:
        await cb.message.answer_photo(photos[0], caption=text, reply_markup=markup)
    else:
        if photos:
            await cb.message.answer_media_group([InputMediaPhoto(media=f) for f in photos[:10]])
        await cb.message.answer(text, reply_markup=markup)


# ---------- Статические разделы ----------
@router.callback_query(F.data == "menu:services")
async def services(cb: CallbackQuery) -> None:
    await cb.answer()
    text = await crud.get_setting("services") or texts.DEFAULT_SERVICES
    await show(cb, text, kb.with_order())


@router.callback_query(F.data == "menu:about")
async def about(cb: CallbackQuery) -> None:
    await cb.answer()
    text = await crud.get_setting("about") or texts.DEFAULT_ABOUT
    await show(cb, text, kb.with_order())


@router.callback_query(F.data == "menu:contacts")
async def contacts(cb: CallbackQuery, config: Config) -> None:
    await cb.answer()
    custom = await crud.get_setting("contacts")

    buttons: list[tuple[str, str]] = []
    lines: list[str] = []
    if config.contact_telegram:
        buttons.append(("Telegram", _tg_url(config.contact_telegram)))
    if config.contact_instagram:
        buttons.append(("Instagram", _ig_url(config.contact_instagram)))
    if config.contact_website:
        buttons.append(("Сайт", config.contact_website))
    if config.contact_email:
        lines.append(f"✉️ {texts.e(config.contact_email)}")

    if custom:
        text = custom
    elif buttons or lines:
        text = "✦ <b>Контакты</b>" + ("\n\n" + "\n".join(lines) if lines else "")
    else:
        text = texts.NO_CONTACTS

    extra = kb.url_buttons(buttons)
    markup = kb.with_order(extra or None)
    await show(cb, text, markup)
