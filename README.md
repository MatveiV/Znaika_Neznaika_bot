# Боты для Telegram: Незнайка (без памяти) и Знайка (с памятью)

Проект демонстрирует разницу между LLM без памяти и LLM с краткосрочной и долгосрочной памятью.

- **Незнайка** (`@neznayka_shortmemory_bot`) — отвечает только на текущее сообщение.
- **Знайка** (`@znaika_longmemory_bot`) — использует:
  - краткосрочную память (история последних сообщений в RAM);
  - долгосрочную память (тезисы в SQLite);
  - структурированный JSON-ответ с полями `theses` и `message`;
  - команды `/reset`, `/resetall`, `/mytheses`.

## Архитектура

### C4 (Container)
```mermaid
flowchart LR
    user["Пользователь Telegram"]
    tg["Telegram Bot API"]
    nezn["Neznayka Service\nbot_neznayka.py"]
    zna["Znaika Service\nbot_znaika.py"]
    proxy["Proxy API / OpenAI-compatible API"]
    mem["ShortTermMemory\nmemory.py"]
    db["SQLite\n/data/bot_database.db"]

    user <--> tg
    tg <--> nezn
    tg <--> zna
    nezn --> proxy
    zna --> proxy
    zna <--> mem
    zna <--> db
```

### UML Sequence (Знайка, обычный запрос)
```mermaid
sequenceDiagram
    participant U as User
    participant T as Telegram
    participant B as Znaika Bot
    participant M as ShortTermMemory
    participant D as SQLite DB
    participant L as Proxy/OpenAI API

    U->>T: Сообщение
    T->>B: Update
    B->>M: get_history(user_id)
    B->>D: get_theses/search_theses
    B->>L: chat.completions.create(JSON schema)
    L-->>B: {"theses":[...], "message":"..."}
    B->>D: save_theses(user_id, theses)
    B->>M: add_message(user/assistant)
    B-->>T: message
    T-->>U: Ответ бота
```

## Функции проекта

### Незнайка (без памяти)
- Каждое сообщение отправляется в LLM без истории.
- Проверочный сценарий: вопрос "Какой был мой первый вопрос?" -> бот не помнит контекст.

### Знайка (с памятью)
- Добавляет историю диалога в текущий запрос.
- Загружает сохраненные тезисы из SQLite и добавляет их в system prompt.
- Сохраняет новые тезисы после каждого ответа.
- Поддерживает:
  - `/mytheses` — показать сохраненные тезисы;
  - `/reset` — очистить краткосрочную память;
  - `/resetall` — очистить краткосрочную и долгосрочную память.

## Быстрый старт

### 1) Установка зависимостей
```bash
py -3.11 -m venv .venv311
.\.venv311\Scripts\python.exe -m pip install -r requirements.txt
```

### 2) Настройка `.env`
```env
TELEGRAM_TOKEN_NEZNAYKA=...
TELEGRAM_TOKEN_ZNAIKA=...
PROXY_API_KEY=...
# optional:
# OPENAI_BASE_URL=https://api.proxyapi.ru/openai/v1
```

### 3) Управление ботами (Windows PowerShell)
```powershell
.\manage_bots.ps1 -Action status
.\manage_bots.ps1 -Action start
.\manage_bots.ps1 -Action stop
.\manage_bots.ps1 -Action restart
```

Логи пишутся в `logs/`:
- `logs/neznayka.log`, `logs/neznayka.err.log`
- `logs/znaika.log`, `logs/znaika.err.log`

### 4) Docker запуск
```bash
docker compose up -d --build
```

`Znaika` хранит БД в `./data` через volume, поэтому данные переживают перезапуск контейнера.

## Проверка выполнения задания урока

1. **Сравнение моделей**  
   Выполнено: реализованы и протестированы 2 бота (с памятью и без памяти), поведение отличается на контекстных вопросах.

2. **Долгосрочная память**  
   Выполнено: тезисы сохраняются в SQLite и подмешиваются в system prompt при новых запросах.

3. **Управление контекстом**  
   Выполнено: есть команды сброса памяти (`/reset`, `/resetall`) и просмотра сохраненных тезисов (`/mytheses`).