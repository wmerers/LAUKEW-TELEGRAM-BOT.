from __future__ import annotations

import math

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from database.models import Order, Project
from texts import CATEGORIES, SERVICE_CHOICES, STATUS_LABELS, TEXT_KEYS

PAGE_SIZE = 6
HOME = InlineKeyboardButton(text="🏠 Меню", callback_data="menu:main")


def main_menu() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="🤍 Портфолио", callback_data="menu:portfolio")
    b.button(text="🌐 Веб-сайты", callback_data="menu:web")
    b.button(text="🛍 Дизайн маркетплейсов", callback_data="menu:market")
    b.button(text="✦ Услуги", callback_data="menu:services")
    b.button(text="🤎 Обо мне", callback_data="menu:about")
    b.button(text="✉️ Контакты", callback_data="menu:contacts")
    b.button(text="◽️ Заказать проект", callback_data="menu:order")
    b.adjust(2, 2, 2, 1)
    return b.as_markup()


def home_only() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[HOME]])


def with_order(extra: list[InlineKeyboardButton] | None = None) -> InlineKeyboardMarkup:
    rows = []
    if extra:
        rows.append(extra)
    rows.append([InlineKeyboardButton(text="◽️ Заказать проект", callback_data="menu:order")])
    rows.append([HOME])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def projects_list(projects: list[Project], cat: str, page: int) -> InlineKeyboardMarkup:
    pages = max(1, math.ceil(len(projects) / PAGE_SIZE))
    page = min(max(page, 0), pages - 1)
    b = InlineKeyboardBuilder()
    for p in projects[page * PAGE_SIZE:(page + 1) * PAGE_SIZE]:
        b.button(text=f"▫️ {p.title[:50]}", callback_data=f"proj:{p.id}:{cat}")
    b.adjust(1)
    if pages > 1:
        nav = []
        if page > 0:
            nav.append(InlineKeyboardButton(text="←", callback_data=f"list:{cat}:{page - 1}"))
        nav.append(InlineKeyboardButton(text=f"{page + 1}/{pages}", callback_data="noop"))
        if page < pages - 1:
            nav.append(InlineKeyboardButton(text="→", callback_data=f"list:{cat}:{page + 1}"))
        b.row(*nav)
    b.row(HOME)
    return b.as_markup()


def project_view(project: Project, cat: str) -> InlineKeyboardMarkup:
    rows = []
    if project.link:
        rows.append([InlineKeyboardButton(text="🔗 Открыть проект", url=project.link)])
    rows.append([InlineKeyboardButton(text="← К списку", callback_data=f"list:{cat}:0")])
    rows.append([InlineKeyboardButton(text="◽️ Заказать проект", callback_data="menu:order")])
    rows.append([HOME])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def url_buttons(items: list[tuple[str, str]]) -> list[InlineKeyboardButton]:
    return [InlineKeyboardButton(text=t, url=u) for t, u in items]


# ---------- Форма заказа ----------
def cancel_order(extra: list[InlineKeyboardButton] | None = None) -> InlineKeyboardMarkup:
    rows = []
    if extra:
        rows.append(extra)
    rows.append([InlineKeyboardButton(text="✖️ Отмена", callback_data="menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def order_services() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for key, label in SERVICE_CHOICES.items():
        b.button(text=label, callback_data=f"ord:svc:{key}")
    b.adjust(1)
    b.row(InlineKeyboardButton(text="✖️ Отмена", callback_data="menu:main"))
    return b.as_markup()


def order_confirm() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Отправить заявку", callback_data="ord:send")],
        [InlineKeyboardButton(text="✖️ Отмена", callback_data="menu:main")],
    ])


# ---------- Админ-панель ----------
def admin_menu() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="➕ Добавить проект", callback_data="adm:add")
    b.button(text="🗑 Удалить проект", callback_data="adm:del")
    b.button(text="📥 Заявки", callback_data="adm:orders")
    b.button(text="✏️ Тексты разделов", callback_data="adm:texts")
    b.adjust(2, 2)
    b.row(HOME)
    return b.as_markup()


def admin_back() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="← Админ-панель", callback_data="adm:home")]
    ])


def admin_cancel(extra: list[InlineKeyboardButton] | None = None) -> InlineKeyboardMarkup:
    rows = []
    if extra:
        rows.append(extra)
    rows.append([InlineKeyboardButton(text="✖️ Отмена", callback_data="adm:home")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_categories() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for key, label in CATEGORIES.items():
        b.button(text=label, callback_data=f"adm:cat:{key}")
    b.adjust(1)
    b.row(InlineKeyboardButton(text="✖️ Отмена", callback_data="adm:home"))
    return b.as_markup()


def admin_projects_delete(projects: list[Project]) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for p in projects[:30]:
        label = CATEGORIES.get(p.category, "")
        b.button(text=f"🗑 {p.title[:40]} · {label}", callback_data=f"adm:delask:{p.id}")
    b.adjust(1)
    b.row(InlineKeyboardButton(text="← Админ-панель", callback_data="adm:home"))
    return b.as_markup()


def admin_confirm_delete(project_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🗑 Да, удалить", callback_data=f"adm:delyes:{project_id}")],
        [InlineKeyboardButton(text="← Назад", callback_data="adm:del")],
    ])


def admin_orders(orders: list[Order]) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for o in orders:
        mark = "🆕" if o.status == "new" else "✅"
        b.button(text=f"{mark} №{o.id} · {o.name[:25]}", callback_data=f"adm:order:{o.id}")
    b.adjust(1)
    b.row(InlineKeyboardButton(text="← Админ-панель", callback_data="adm:home"))
    return b.as_markup()


def admin_order_view(order: Order) -> InlineKeyboardMarkup:
    rows = []
    if order.status == "new":
        rows.append([InlineKeyboardButton(text="✅ Отметить обработанной", callback_data=f"adm:odone:{order.id}")])
    rows.append([InlineKeyboardButton(text="← К заявкам", callback_data="adm:orders")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_texts() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for key, label in TEXT_KEYS.items():
        b.button(text=f"✏️ {label}", callback_data=f"adm:txt:{key}")
    b.adjust(1)
    b.row(InlineKeyboardButton(text="← Админ-панель", callback_data="adm:home"))
    return b.as_markup()
