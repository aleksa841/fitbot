import asyncio
from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
import socket
from config import TELEGRAM_TOKEN
from middlewares import LoggingMiddleware
from handlers import dp

# запуск бота
async def main():
    print('Бот запущен!')
    session = AiohttpSession()
    dp.message.middleware(LoggingMiddleware())

    session._connector_init['family'] = socket.AF_INET
    session._should_reset_connector = True

    bot = Bot(token=TELEGRAM_TOKEN, session=session)
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == '__main__':
    asyncio.run(main())