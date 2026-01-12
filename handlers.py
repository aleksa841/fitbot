from aiogram import Dispatcher
from aiogram.types import Message
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext

from utils import load_users, save_users, process_user, calc_burned_calories, normalize
from api import get_food_calories
from states import Form, Food

import numpy as np

dp = Dispatcher()

# команда start
@dp.message(Command('start'))
async def say_hello(message: Message):
    await message.answer(
        "Привет!👋 Я помогу считать воду, калории и тренировки.\n\n"
        "Напиши /help, чтобы увидеть список команд"
        )

@dp.message(Command('set_profile'))
async def start_form(message: Message, state: FSMContext):
    await message.reply('Введите ваше имя')
    await state.set_state(Form.name)

@dp.message(Form.name)
async def process_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text.strip())
    await message.reply('Введите ваш возраст')
    await state.set_state(Form.age)

@dp.message(Form.age)
async def process_age(message: Message, state: FSMContext):
    try:
        age = int(message.text)
    except ValueError:
        await message.reply('Введите возраст числом, например: 18')
        return

    await state.update_data(age=age)
    await message.reply('Укажите ваш пол (м/ж)')
    await state.set_state(Form.gender)

@dp.message(Form.gender)
async def process_gender(message: Message, state: FSMContext):
    gender = message.text.strip().lower()

    if gender != 'ж' and gender != 'м':
        await message.reply('Укажите пол в формате: ж - женский, м - мужской')
        return

    await state.update_data(gender=gender)
    await message.reply('Укажите ваш рост (в см)')
    await state.set_state(Form.height)

@dp.message(Form.height)
async def process_height(message: Message, state: FSMContext):
    try:
        height = int(message.text)
    except ValueError:
        await message.reply('Введите рост числом, например: 175')
        return

    await state.update_data(height=height)
    await message.reply('Укажите ваш вес (в кг)')
    await state.set_state(Form.weight)

@dp.message(Form.weight)
async def process_weight(message: Message, state: FSMContext):
    try:
        weight = int(message.text)
    except ValueError:
        await message.reply('Введите вес числом, например: 70')
        return

    await state.update_data(weight=weight)
    await message.reply('Сколько минут активности у вас в день в среднем?')
    await state.set_state(Form.activity)

@dp.message(Form.activity)
async def process_activity(message: Message, state: FSMContext):
    try:
        activity = int(message.text)
    except ValueError:
        await message.reply('Введите число минут, например: 10')
        return

    await state.update_data(activity=activity)
    await message.reply('В каком городе вы находитесь (введите название на английском, например, Moscow)?')
    await state.set_state(Form.city)

@dp.message(Form.city)
async def process_city(message: Message, state: FSMContext):
    city = message.text.strip()
    await state.update_data(city=city)

    data = await state.get_data()
    user_id = str(message.from_user.id)
    user_info, current_temp = await process_user(data, user_id, city)

    users = load_users()
    users.update(user_info)
    save_users(users)

    response = f"""
    ✅ Профиль сохранён!
    Город: {city}
    Температура сейчас: {np.round(current_temp, 2)}°C
    
    🎯 Нормы на день:
    - Вода: {int(user_info[user_id]['water_goal'])} мл
    - Калории: {int(user_info[user_id]['calorie_goal'])} ккал
    """

    await message.answer(response)
    await state.clear()

@dp.message(Command('get_profile'))
async def get_profile(message: Message):

    users = load_users()
    user_id = str(message.from_user.id)
    data = users.get(user_id)

    if not data:
        await message.reply('Сначала нужно настроить профиль командой /set_profile')
        return

    gender_map = {"м": "Мужской", "ж": "Женский"}

    response = f"""👤 **Ваш профиль**

    📛 Имя: {data.get('name', '—')}
    🎂 Возраст: {data.get('age', '—')} лет
    🚻 Пол: {gender_map.get(data.get('gender'), '—')}
    📏 Рост: {data.get('height', '—')} см
    ⚖️ Вес: {data.get('weight', '—')} кг
    🏃 Активность: {data.get('activity', '—')} мин/день
    🌍 Город: {data.get('city', '—')}

    🎯 **Дневные цели**
    💧 Вода: {int(data.get('water_goal', 0))} мл
    🔥 Калории: {int(data.get('calorie_goal', 0))} ккал

    📊 **Текущий прогресс**
    💧 Выпито воды: {int(data.get('logged_water', 0))} мл
    🍽 Потреблено калорий: {round(float(data.get('logged_calories', 0)), 1)} ккал
    🏋️ Сожжено калорий: {round(float(data.get('burned_calories', 0)), 1)} ккал
    """

    await message.answer(response, parse_mode="Markdown")

@dp.message(Command('set_calorie_goal'))
async def get_profile(message: Message, command: CommandObject):

    users = load_users()
    user_id = str(message.from_user.id)
    data = users.get(user_id)

    if not data:
        await message.reply('Сначала нужно настроить профиль командой /set_profile')
        return
    
    if not command.args:
        await message.reply('Нужно указать цель по калориям: /set_calorie_goal 2000')
        return

    try:
        calorie_goal = int(command.args)
        if calorie_goal <= 0:
            raise ValueError
    except calorie_goal:
        await message.reply('Введите количество калорий числом, например: /set_calorie_goal 2000')
        return
    
    data['calorie_goal'] = calorie_goal
    users[user_id] = data
    save_users(users)

    await message.reply(f'🎯 Цель по калориям обновлена, дневная калорийность: {int(calorie_goal)}')

@dp.message(Command('log_water'))
async def log_water(message: Message, command: CommandObject):

    users = load_users()
    user_id = str(message.from_user.id)
    data = users.get(user_id)

    if not data:
        await message.reply('Сначала нужно настроить профиль командой /set_profile')
        return

    if not command.args:
        await message.reply('Нужно указать мл воды: /log_water 250')
        return

    try:
        water = int(command.args)
        if water <= 0:
            raise ValueError
    except ValueError:
        await message.reply('Введите количество мл числом, например: /log_water 250')
        return
    
    data['logged_water'] += water
    users[user_id] = data
    save_users(users)

    water_goal = float(data['water_goal'])
    left = max(0, water_goal - data['logged_water'])
    await message.reply(f'Сегодня осталось выпить воды: {int(left)} мл')

@dp.message(Command('log_workout'))
async def log_water(message: Message, command: CommandObject):

    users = load_users()
    user_id = str(message.from_user.id)
    data = users.get(user_id)

    if not data:
        await message.reply('Сначала нужно настроить профиль командой /set_profile')
        return

    if not command.args:
        await message.reply('Укажите название и минуты: /log_workout бег 30')
        return
    
    parts = command.args.split()
    if len(parts) != 2:
        await message.reply('Формат: /log_workout <тип> <минуты> например: /log_workout бег 30')

    query, minutes = parts
    try:
        minutes = int(minutes)
    except ValueError:
        await message.reply('Минуты должны быть числом, например: /log_workout бег 30')
        return

    user_weight = data['weight']
    activity, calories = calc_burned_calories(query, minutes, user_weight)
    coef_water = minutes // 30

    if activity is not None:
        data['burned_calories'] += calories

        add_water = int(coef_water*200)
        data['water_goal'] += add_water

        users[user_id] = data
        save_users(users)

        response = f"""
        💪 Отличная работа!
        🏃 {activity} — {minutes} минут
        🔥 Сожжено: {round(calories, 1)} ккал
        💧 Рекомендация: +{add_water} мл воды
        """

        await message.reply(response)
    
    else: 
        await message.reply(f"Активность не найдена, уточните запрос")

@dp.message(Command('log_food'))
async def log_food(message: Message, command: CommandObject, state: FSMContext):

    query = command.args
    if not query:
        await message.reply('Используйте: /log_food банан')
        return

    product_name = normalize(query.strip())
    found_name, calories = await get_food_calories(product_name)

    if not found_name or calories is None:
        await message.reply('Не получилось найти продукт или калории на 100 г. Попробуйте, пожалуйста, уточнить запрос')
        return

    await state.set_state(Food.product_name)
    await state.set_state(Food.kkal_per_100g)

    await state.update_data(product_name=found_name, kkal_per_100g=float(calories))
    await state.set_state(Food.g_eaten)

    await message.reply(f'{found_name} — {calories} ккал на 100 г. Сколько грамм вы съели?')


@dp.message(Food.g_eaten)
async def process_food(message: Message, state: FSMContext):
    data = await state.get_data()

    try:
        g_eaten = float(message.text.replace(',', '.'))
    except ValueError:
        await message.answer('Введите граммы числом, например: 150')
        return
    await state.update_data(g_eaten=message.text)

    kkal_per_100g = float(data['kkal_per_100g'])
    total_calories = kkal_per_100g * g_eaten / 100

    user_id = str(message.from_user.id)

    users = load_users()
    user_data = users.get(user_id)

    if not user_data:
        await message.reply('Вы получили {total_calories} ккал, для сохранения истории сначала нужно настроить профиль командой /set_profile')
        await state.clear()
        return

    user_data['logged_calories'] += total_calories
    users[user_id] = user_data
    save_users(users)

    await message.answer(f'Записано: {np.round(total_calories, 1)} ккал')
    await state.clear()

@dp.message(Command('check_progress'))
async def check_progress(message: Message):

    users = load_users()
    user_id = str(message.from_user.id)
    data = users.get(user_id)

    if not data:
        await message.reply('Сначала нужно настроить профиль командой /set_profile')
        return

    water_left = max(0, float(data['water_goal']) - float(data['logged_water']))
    net_cal = float(data['logged_calories']) - float(data['burned_calories'])
    cal_left = float(data['calorie_goal']) - net_cal

    response = f"""
    📊 Прогресс:
        Вода:
        - Выпито: {np.round(data['logged_water'], 1)} мл из {np.round(data['water_goal'], 1)} мл.
        - Осталось: {np.round(water_left, 21)} мл.

        Калории:
        - Потреблено: {np.round(data['logged_calories'], 1)} ккал из {np.round(data['calorie_goal'], 1)} ккал.
        - Сожжено: {np.round(data['burned_calories'], 1)} ккал.
        - Баланс: {np.round(net_cal, 1)} ккал.
        - Осталось до цели: {np.round(cal_left, 2)} ккал.
    """

    await message.reply(response)

@dp.message(Command('clear_progress'))
async def check_progress(message: Message):

    users = load_users()
    user_id = str(message.from_user.id)
    data = users.get(user_id)

    if not data:
        await message.reply('Сначала нужно настроить профиль командой /set_profile')
        return

    data['logged_water'] = 0
    data['logged_calories'] = 0
    data['burned_calories'] = 0

    users[user_id] = data
    save_users(users)

    await message.reply('Ваш прогресс сброшен')

@dp.message(Command('update_daily_goals'))
async def update_daily_goals(message: Message):

    users = load_users()
    user_id = str(message.from_user.id)
    data = users.get(user_id)

    if not data:
        await message.reply('Сначала нужно настроить профиль командой /set_profile')
        return

    city = data['city']
    user_info, current_temp = await process_user(data, user_id)
    users.update(user_info)
    save_users(users)

    response = f"""
    ✅ Цели пересчитаны!
    Город: {city}
    Температура сейчас: {np.round(current_temp, 2)}°C

    🎯 Новые нормы на день:
    - Вода: {int(user_info[user_id]['water_goal'])} мл
    - Калории: {int(user_info[user_id]['calorie_goal'])} ккал
    """
    await message.answer(response)

@dp.message(Command('help'))
async def update_daily_goals(message: Message):

    response = f"""
    🤖 Помощь по боту

    👤 Профиль:
    • /set_profile — настроить профиль (вес, рост, активность, город)
    • /get_profile — посмотреть профиль
    • /set_calorie_goal 2500 — задать цель по калориям вручную
    • /update_daily_goals — пересчитать дневные нормы (с учётом погоды)

    💧 Вода:
    • /log_water 250 — записать выпитую воду (+ мл)

    🍽 Еда:
    • /log_food банан — найти продукт (далее указать граммы)

    🏋️ Тренировки:
    • /log_workout бег 30 — записать тренировку (+ минуты)

    📊 Прогресс:
    • /check_progress — текущий прогресс за день
    • /clear_progress — сброс дневного прогресса

    ℹ️ Советы:
    • Названия продуктов и тренировок лучше писать на русском языке
    • Если бот не понял запрос — попробуйте уточнить название
    • Сначала обязательно выполните /set_profile
    """

    await message.answer(response)
