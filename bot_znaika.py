import asyncio
import logging
import json
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from openai import AsyncOpenAI
from config import (
    TELEGRAM_TOKEN_ZNAIKA,
    OPENAI_API_KEY,
    OPENAI_BASE_URL,
    OPENAI_MODEL,
    SYSTEM_PROMPT_ZNAIKA,
    MAX_HISTORY_LENGTH
)
from memory import ShortTermMemory
from db import Database
from structured_output import ThesisResponse

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Инициализация
bot = Bot(token=TELEGRAM_TOKEN_ZNAIKA)
dp = Dispatcher()
client = AsyncOpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_BASE_URL)
memory = ShortTermMemory(max_history=MAX_HISTORY_LENGTH)
db = Database()

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    """Обработчик команды /start"""
    await message.answer(
        "🧠 Привет! Я Знайка!\n\n"
        "Я обладаю отличной памятью и помню всё, о чём мы говорили.\n"
        "Я сохраняю последние 20 сообщений в краткосрочной памяти,\n"
        "а важные факты записываю в долгосрочную базу данных.\n\n"
        "Доступные команды:\n"
        "/help - помощь\n"
        "/reset - очистить краткосрочную память\n"
        "/resetall - очистка всей памяти\n"
        "/mytheses - показать сохранённые тезисы\n\n"
        "Спрашивай что угодно!"
    )

@dp.message(Command("help"))
async def cmd_help(message: types.Message):
    """Обработчик команды /help"""
    await message.answer(
        "🧠 Команды Знайки:\n\n"
        "/reset - очистить историю текущего диалога\n"
        "/resetall - очистить всю память (историю и тезисы)\n"
        "/mytheses - показать сохранённые в БД тезисы\n"
        "/start - начать заново\n\n"
        "Я запоминаю последние 20 сообщений и сохраняю важные факты в базу данных!\n"
        "Даже после перезапуска бота я помню, о чём мы говорили!"
    )

@dp.message(Command("reset"))
async def cmd_reset(message: types.Message):
    """Очистка краткосрочной памяти"""
    user_id = message.from_user.id
    memory.clear_history(user_id)
    await message.answer(
        "🧹 Краткосрочная память очищена!\n"
        "Теперь я забыл наш текущий разговор, но долгосрочные тезисы сохранены.\n"
        "Можешь спросить /mytheses, чтобы увидеть, что я помню из важного."
    )

@dp.message(Command("resetall"))
async def cmd_reset_all(message: types.Message):
    """Полная очистка краткосрочной и долгосрочной памяти"""
    user_id = message.from_user.id
    memory.clear_history(user_id)
    db.clear_user_data(user_id)
    await message.answer(
        "🗑️ Вся память очищена!\n"
        "Я удалил историю текущего диалога и сохранённые тезисы из базы.\n"
        "Теперь начинаем с чистого листа."
    )

@dp.message(Command("mytheses"))
async def cmd_mytheses(message: types.Message):
    """Показать сохранённые тезисы из БД"""
    user_id = message.from_user.id
    theses = db.get_theses(user_id, limit=10)
    
    if not theses:
        await message.answer(
            "📭 У меня пока нет сохранённых тезисов о тебе.\n"
            "Поговори со мной, и я начну запоминать важные факты!"
        )
        return
    
    response = "📚 **Твои сохранённые тезисы:**\n\n"
    for i, item in enumerate(theses, 1):
        response += f"{i}. {item['thesis']}\n"
    
    await message.answer(response, parse_mode="Markdown")

def build_long_term_context(user_id: int, user_message: str) -> str:
    """Собирает контекст из долгосрочной памяти (последние + релевантные тезисы)."""
    all_candidates = []

    recent = db.get_theses(user_id, limit=10)
    all_candidates.extend([item["thesis"] for item in recent])

    for keyword in user_message.lower().split():
        if len(keyword) > 3:
            all_candidates.extend(db.search_theses(user_id, keyword))

    unique_theses = []
    seen = set()
    for thesis in all_candidates:
        if thesis not in seen:
            seen.add(thesis)
            unique_theses.append(thesis)
        if len(unique_theses) >= 12:
            break

    if unique_theses:
        context = "\n".join([f"- {thesis}" for thesis in unique_theses])
        return f"\n\nДолгосрочная память пользователя (тезисы из базы данных):\n{context}"
    return ""


async def get_structured_response(messages: list[dict]) -> ThesisResponse:
    """
    Получает структурированный JSON-ответ через совместимый chat.completions.create.
    Работает с Proxy API без beta.parse.
    """
    response = await client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=messages,
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "thesis_response",
                "strict": True,
                "schema": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "theses": {
                            "type": "array",
                            "items": {"type": "string"}
                        },
                        "message": {"type": "string"}
                    },
                    "required": ["theses", "message"]
                }
            }
        },
        max_tokens=3000,
        temperature=0.7
    )

    raw_content = response.choices[0].message.content or ""
    parsed_json = json.loads(raw_content)
    return ThesisResponse.model_validate(parsed_json)

@dp.message()
async def handle_message(message: types.Message):
    """Обработка сообщений с памятью"""
    try:
        user_message = message.text
        user_id = message.from_user.id
        
        logger.info(f"User {user_id}: {user_message}")
        
        # Отправляем статус "печатает"
        await bot.send_chat_action(message.chat.id, "typing")
        
        # Получаем релевантные тезисы из долгосрочной памяти
        long_term_context = build_long_term_context(user_id, user_message)
        
        # Формируем системный промпт с долгосрочным контекстом
        system_prompt = SYSTEM_PROMPT_ZNAIKA
        if long_term_context:
            system_prompt += f"\n\nДополнительная информация из базы знаний:{long_term_context}"
        
        # Получаем историю диалога (краткосрочная память)
        history = memory.get_history(user_id)
        
        # Формируем сообщения для API
        messages = [
            {"role": "system", "content": system_prompt},
            *history,
            {"role": "user", "content": user_message}
        ]
        
        # Запрос к OpenAI со структурированным выводом (JSON schema)
        parsed_response = await get_structured_response(messages)
        
        # Сохраняем тезисы в долгосрочную память (БД)
        if parsed_response.theses:
            db.save_theses(user_id, parsed_response.theses)
            logger.info(f"Saved theses for user {user_id}: {parsed_response.theses}")
            
            # Логируем тезисы в консоль
            logger.info("=" * 50)
            logger.info(f"THESES for user {user_id}:")
            for thesis in parsed_response.theses:
                logger.info(f"  • {thesis}")
            logger.info("=" * 50)
        
        # Сохраняем сообщения в краткосрочную память
        memory.add_message(user_id, "user", user_message)
        memory.add_message(user_id, "assistant", parsed_response.message)
        
        # Отправляем ответ пользователю
        await message.answer(parsed_response.message)
        
    except Exception as e:
        logger.error(f"Error in handle_message: {e}", exc_info=True)
        
        # Fallback: обычный запрос без структурированного вывода
        try:
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT_ZNAIKA},
                *memory.get_history(user_id),
                {"role": "user", "content": user_message}
            ]
            
            response = await client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=messages,
                max_tokens=1000,
                temperature=0.7
            )
            
            ai_response = response.choices[0].message.content
            
            memory.add_message(user_id, "user", user_message)
            memory.add_message(user_id, "assistant", ai_response)
            
            await message.answer(ai_response)
            
        except Exception as fallback_error:
            logger.error(f"Fallback error: {fallback_error}")
            await message.answer("😔 Извини, произошла ошибка. Попробуй позже.")

async def main():
    """Запуск бота"""
    logger.info("Starting Znaika bot (with memory)...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())