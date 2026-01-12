import json
import os
import pandas as pd
import re
from api import get_temp
from config import USERS_PATH, ACTIVITIES_PATH

def load_users(path: str = USERS_PATH):
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return {}
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except json.JSONDecodeError:
        return {}    
    
def save_users(users: dict, path: str = USERS_PATH):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(users, f, ensure_ascii=False, indent=2)

async def process_user(data: dict, user_id: str, city: str = None):

    user_info = {}

    age = int(data.get('age'))
    gender = data.get('gender')
    height = int(data.get('height'))
    weight = int(data.get('weight'))
    activity = int(data.get('activity'))

    if city == None:
        city = data.get('city')
        
    current_temp = await get_temp(city)
    if current_temp is None:
        current_temp = 20.0
    print(current_temp)

    data['calorie_goal'] = calc_calorie_goal(age, gender, height, weight, activity)
    data['water_goal'] = calc_water_goal(weight, activity, current_temp)
    data['logged_water'] = 0
    data['logged_calories'] = 0
    data['burned_calories'] = 0

    user_info[user_id] = data
    return user_info, current_temp

def calc_calorie_goal(age: int, gender: str, height: int, weight: int, activity: int):
    if activity < 5:
        activity_coef = 1.2
    elif activity >= 5 and activity < 10:
        activity_coef = 1.375
    elif activity >= 10 and activity < 20:
        activity_coef = 1.55
    else:
        activity_coef = 1.725

    if gender == 'м':
        return ((10 * weight) + (6.25 * height) - (5 * age) + 5) * activity_coef
    elif gender == 'ж':
        return ((10 * weight) + (6.25 * height) - (5 * age) - 161) * activity_coef
    else:
        return 'Пол указан некорректно'
    
def calc_water_goal(weight: int, activity: int, current_temp: float):
    coef_ = activity // 30
    weather_flg = (current_temp > 25)
    return weight*30 + 500*coef_ + weather_flg*500

def normalize(text: str):
    text = text.lower().strip()
    text = text.replace("ё", "е")
    text = re.sub(r"[^a-zа-я0-9\s]+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text

def search_activity(query: str, activity_info_path: str = ACTIVITIES_PATH):

    q = normalize(query)
    workouts = pd.read_csv(activity_info_path)
    workouts['tags_list'] = workouts['tags_list'].apply(lambda x: eval(x))

    for _, row in workouts.iterrows():
        tags = row['tags_list']

        if q in tags:
            return row
        
        for tag in tags:
            if tag and tag in q:
                return row
    
    return None

def calc_burned_calories(query: str, minutes: int, user_weight: int):

    res = search_activity(query)
    if res is not None:
        met = res['met']
        activity = res['activity']

        hours = minutes / 60
        calories = met * user_weight * hours
        return activity, calories
    
    else:
        return None, None