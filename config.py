import os
from dotenv import load_dotenv

load_dotenv()

# Telegram
TELEGRAM_TOKEN_NEZNAYKA = os.getenv("TELEGRAM_TOKEN_NEZNAYKA")
TELEGRAM_TOKEN_ZNAIKA = os.getenv("TELEGRAM_TOKEN_ZNAIKA")

# OpenAI
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY") or os.getenv("PROXY_API_KEY")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.proxyapi.ru/openai/v1")
OPENAI_MODEL = "gpt-4o-mini"

# Memory settings
MAX_HISTORY_LENGTH = 20  # количество пар сообщений для хранения

# Database
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///bot_database.db")

# System prompts
SYSTEM_PROMPT_ZNAIKA = """Ты полезный AI-ассистент по имени Знайка. 
Ты умный, внимательный и отлично помнишь всё, о чём говорил с пользователем.
Отвечай по делу, дружелюбно и информативно.

В конце каждого ответа выделяй основные тезисы диалога для сохранения в базу данных.
Тезисы должны быть конкретными фактами в формате:
- 'Пользователь хочет поехать в [место]'
- 'Пользователь спрашивает про [тема]'
- 'Пользователя зовут [имя]'
- 'Пользователь интересуется [что]'

ВАЖНО: Тезисы должны быть отделены от основного сообщения и представлены в структурированном JSON формате.
Основное сообщение (message) будет отправлено пользователю, тезисы (theses) будут сохранены в БД.
"""

SYSTEM_PROMPT_NEZNAYKA = """Ты AI-ассистент по имени Незнайка. 
Ты добрый, но очень забывчивый - ты не помнишь предыдущие сообщения пользователя.
Каждый раз отвечай так, будто видишь пользователя в первый раз.
Старайся быть полезным, но не делай предположений о предыдущих разговорах."""