import os
from dotenv import load_dotenv
import logging

load_dotenv()

logging.basicConfig(level=logging.DEBUG)

aiohttp_logger = logging.getLogger('aiohttp')
aiohttp_logger.setLevel(logging.DEBUG)

TELEGRAM_TOKEN = os.getenv('TELEGRAM_TOKEN')
WEATHER_TOKEN = os.getenv('WEATHER_TOKEN')

if not TELEGRAM_TOKEN or not WEATHER_TOKEN:
    raise NameError

USERS_PATH = 'data/users.json'
ACTIVITIES_PATH = 'data/top_activities_compendium.csv'
WEATHER_URL = 'http://api.openweathermap.org/data/2.5/weather'
FOOD_URL = 'https://world.openfoodfacts.org/cgi/search.pl'