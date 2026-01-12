from aiogram.fsm.state import State, StatesGroup

# калорийность еды
class Food(StatesGroup):
    product_name = State()
    kkal_per_100g = State()
    g_eaten = State()

# профиль пользователя
class Form(StatesGroup):
    name = State()
    age = State()
    gender = State()
    height = State()
    weight = State()
    activity = State()
    city = State()