import asyncio
import aiohttp
from config import WEATHER_TOKEN, WEATHER_URL, FOOD_URL

async def get_food_calories(product_name: str, url: str = FOOD_URL):
    params = {
        'action': 'process',
        'search_terms': product_name,
        'json': 'true'
    }

    async with aiohttp.ClientSession() as session:
        try:
            async with session.get(url, params=params, timeout=40) as response:
            
                if response.status != 200:
                    print(f"OpenFoodFacts API error: {response.status}")
                    return None, None
                    
                result = await response.json()
                products = result.get('products', [])

                if not products:
                    return None, None
                
                # берем первый
                first_product = products[0]
                name = first_product.get('product_name', 'Неизвестный продукт')
                kcal = first_product.get('nutriments', {}).get('energy-kcal_100g', 0)

                try:
                    kcal = float(kcal)
                except (TypeError, ValueError):
                        kcal = 0

                return name, kcal
            
        except aiohttp.ClientError as e:
            print(f"OpenFoodFacts client error: {e}")
        except asyncio.TimeoutError:
            print("OpenFoodFacts timeout")

    return None, None


async def get_temp(city: str, api_key: str = WEATHER_TOKEN, url: str = WEATHER_URL):

    params = {
        'q': city,
        'appid': api_key,
        'units': 'metric'
    }

    async with aiohttp.ClientSession() as session:
        try:
            async with session.get(url, params=params, timeout=40) as response:
                if response.status == 200:
                    city_data = await response.json()
                    try:
                        return float(city_data['main']['temp'])
                    except (KeyError, TypeError, ValueError):
                        return None
                return None
            
        except aiohttp.ClientError as e:
            print(f"OpenWeatherMap client error: {e}")
        except asyncio.TimeoutError:
            print("OpenWeatherMap timeout")
    return None