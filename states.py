from aiogram.fsm.state import State, StatesGroup


class OrderForm(StatesGroup):
    name = State()
    contact = State()
    service = State()
    description = State()
    budget = State()
    confirm = State()


class AddProject(StatesGroup):
    category = State()
    title = State()
    description = State()
    link = State()
    photos = State()


class EditText(StatesGroup):
    value = State()
