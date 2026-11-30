from aiogram import Bot, F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, Message

import texts
from config import Config
from database import crud
from handlers.utils import show
from keyboards import inline as kb
from states import OrderForm

router = Router()


async def _begin(target: Message | CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(OrderForm.name)
    text = "✦ <b>Заказать проект</b>\n\nКак вас зовут?"
    if isinstance(target, CallbackQuery):
        await target.answer()
        await show(target, text, kb.cancel_order())
    else:
        await target.answer(text, reply_markup=kb.cancel_order())


@router.callback_query(F.data == "menu:order")
async def order_from_menu(cb: CallbackQuery, state: FSMContext) -> None:
    await _begin(cb, state)


@router.message(Command("order"))
async def order_from_command(message: Message, state: FSMContext) -> None:
    await _begin(message, state)


@router.message(OrderForm.name, F.text)
async def get_name(message: Message, state: FSMContext) -> None:
    name = message.text.strip()
    if not 2 <= len(name) <= 100:
        await message.answer("Введите имя (от 2 до 100 символов).")
        return
    await state.update_data(name=name)
    await state.set_state(OrderForm.contact)
    extra = None
    if message.from_user.username:
        extra = [InlineKeyboardButton(text=f"Использовать @{message.from_user.username}", callback_data="ord:me")]
    await message.answer(
        "Как с вами связаться?\nTelegram, телефон или email.",
        reply_markup=kb.cancel_order(extra),
    )


async def _ask_service(target: Message | CallbackQuery, state: FSMContext, contact: str) -> None:
    await state.update_data(contact=contact)
    await state.set_state(OrderForm.service)
    text = "Что нужно сделать?"
    if isinstance(target, CallbackQuery):
        await show(target, text, kb.order_services())
    else:
        await target.answer(text, reply_markup=kb.order_services())


@router.callback_query(OrderForm.contact, F.data == "ord:me")
async def use_username(cb: CallbackQuery, state: FSMContext) -> None:
    await cb.answer()
    await _ask_service(cb, state, f"@{cb.from_user.username}")


@router.message(OrderForm.contact, F.text)
async def get_contact(message: Message, state: FSMContext) -> None:
    contact = message.text.strip()
    if not 3 <= len(contact) <= 200:
        await message.answer("Укажите контакт (от 3 до 200 символов).")
        return
    await _ask_service(message, state, contact)


@router.callback_query(OrderForm.service, F.data.startswith("ord:svc:"))
async def get_service(cb: CallbackQuery, state: FSMContext) -> None:
    await cb.answer()
    key = cb.data.split(":")[2]
    await state.update_data(service=texts.SERVICE_CHOICES.get(key, "Другое"))
    await state.set_state(OrderForm.description)
    await show(cb, "Коротко опишите задачу: что нужно сделать, для чего, есть ли пожелания.", kb.cancel_order())


@router.message(OrderForm.description, F.text)
async def get_description(message: Message, state: FSMContext) -> None:
    desc = message.text.strip()
    if not 5 <= len(desc) <= 1500:
        await message.answer("Опишите задачу (от 5 до 1500 символов).")
        return
    await state.update_data(description=desc)
    await state.set_state(OrderForm.budget)
    skip = [InlineKeyboardButton(text="Пропустить", callback_data="ord:skip")]
    await message.answer("Укажите бюджет, если хотите. Этот шаг можно пропустить.", reply_markup=kb.cancel_order(skip))


async def _confirm(target: Message | CallbackQuery, state: FSMContext, budget: str | None) -> None:
    await state.update_data(budget=budget)
    await state.set_state(OrderForm.confirm)
    d = await state.get_data()
    text = (
        "✦ <b>Проверьте заявку</b>\n\n"
        f"Имя: {texts.e(d['name'])}\n"
        f"Контакт: {texts.e(d['contact'])}\n"
        f"Услуга: {texts.e(d['service'])}\n"
        f"Бюджет: {texts.e(budget) if budget else 'не указан'}\n\n"
        f"{texts.e(d['description'])}"
    )
    if isinstance(target, CallbackQuery):
        await show(target, text, kb.order_confirm())
    else:
        await target.answer(text, reply_markup=kb.order_confirm())


@router.callback_query(OrderForm.budget, F.data == "ord:skip")
async def skip_budget(cb: CallbackQuery, state: FSMContext) -> None:
    await cb.answer()
    await _confirm(cb, state, None)


@router.message(OrderForm.budget, F.text)
async def get_budget(message: Message, state: FSMContext) -> None:
    budget = message.text.strip()
    if len(budget) > 100:
        await message.answer("Слишком длинно, уложитесь в 100 символов.")
        return
    await _confirm(message, state, budget)


@router.message(StateFilter(OrderForm.name, OrderForm.contact, OrderForm.description, OrderForm.budget))
async def only_text(message: Message) -> None:
    await message.answer("Пожалуйста, отправьте ответ текстом.")


@router.callback_query(OrderForm.confirm, F.data == "ord:send")
async def send_order(cb: CallbackQuery, state: FSMContext, bot: Bot, config: Config) -> None:
    data = await state.get_data()
    await state.clear()
    await cb.answer()
    user = cb.from_user
    order = await crud.create_order(
        user_id=user.id,
        username=user.username,
        name=data["name"],
        contact=data["contact"],
        service=data["service"],
        description=data["description"],
        budget=data.get("budget"),
    )

    admin_text = (
        f"📥 <b>Новая заявка №{order.id}</b>\n\n"
        f"Имя: {texts.e(order.name)}\n"
        f"Контакт: {texts.e(order.contact)}\n"
        f"Услуга: {texts.e(order.service)}\n"
        f"Бюджет: {texts.e(order.budget) if order.budget else 'не указан'}\n"
        f"Пользователь: <a href=\"tg://user?id={user.id}\">{texts.e(user.full_name)}</a>"
        f"{' (@' + user.username + ')' if user.username else ''}\n\n"
        f"{texts.e(order.description)}"
    )
    for admin_id in config.admin_ids:
        try:
            await bot.send_message(admin_id, admin_text)
        except Exception:  # админ мог не запускать бота
            pass

    await show(
        cb,
        f"✅ <b>Заявка №{order.id} отправлена.</b>\n\nСпасибо! С вами свяжутся по указанному контакту.",
        kb.home_only(),
    )
