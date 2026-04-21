import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from openai import AsyncOpenAI
from config import (
    TELEGRAM_TOKEN_NEZNAYKA, 
    OPENAI_API_KEY, 
    OPENAI_BASE_URL,
    OPENAI_MODEL,
    SYSTEM_PROMPT_NEZNAYKA
)

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Инициализация
bot = Bot(token=TELEGRAM_TOKEN_NEZNAYKA)
dp = Dispatcher()
client = AsyncOpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_BASE_URL)

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    """Обработчик команды /start"""
    await message.answer(
        "👋 Привет! Я Незнайка!\n\n"
        "Я очень забывчивый и не помню предыдущие сообщения.\n"
        "Каждый раз отвечаю так, будто вижу тебя в первый раз.\n\n"
        "Просто напиши мне что-нибудь!"
    )

@dp.message(Command("help"))
async def cmd_help(message: types.Message):
    """Обработчик команды /help"""
    await message.answer(
        "🤔 Я Незнайка, и я ничего не помню!\n\n"
        "Каждое твое сообщение для меня - новое знакомство.\n"
        "У меня нет команд для управления памятью, потому что у меня её просто нет 😅\n\n"
        "Просто пиши, и я постараюсь помочь!"
    )

@dp.message()
async def handle_message(message: types.Message):
    """Обработка всех сообщений (без памяти)"""
    try:
        user_message = message.text
        user_id = message.from_user.id
        
        logger.info(f"User {user_id}: {user_message}")
        
        # Отправляем статус "печатает"
        await bot.send_chat_action(message.chat.id, "typing")
        
        # Запрос к OpenAI без истории
        response = await client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT_NEZNAYKA},
                {"role": "user", "content": user_message}
            ],
            max_tokens=1000,
            temperature=0.7
        )
        
        ai_response = response.choices[0].message.content
        logger.info(f"Assistant response: {ai_response[:100]}...")
        
        await message.answer(ai_response)
        
    except Exception as e:
        logger.error(f"Error in handle_message: {e}")
        await message.answer("😔 Ой, у меня ошибка! Попробуй еще раз.")

async def main():
    """Запуск бота"""
    logger.info("Starting Neznayka bot (without memory)...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())