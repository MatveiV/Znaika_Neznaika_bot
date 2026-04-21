import sqlite3
from typing import List, Dict
import logging
from contextlib import contextmanager
import os

logger = logging.getLogger(__name__)

class Database:
    """Работа с долгосрочной памятью (тезисы в SQLite)"""
    
    def __init__(self, db_path: str | None = None):
        if db_path is None:
            db_path = os.getenv("DB_PATH", "data/bot_database.db")
        self.db_path = db_path
        db_dir = os.path.dirname(self.db_path)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)
        self.init_db()
    
    @contextmanager
    def get_connection(self):
        """Контекстный менеджер для соединения с БД"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            conn.close()
    
    def init_db(self):
        """Инициализация таблицы тезисов"""
        with self.get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS theses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    thesis TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_user_id 
                ON theses(user_id)
            """)
            logger.info("Database initialized")
    
    def save_thesis(self, user_id: int, thesis: str):
        """Сохранить один тезис в БД"""
        with self.get_connection() as conn:
            conn.execute(
                "INSERT INTO theses (user_id, thesis) VALUES (?, ?)",
                (user_id, thesis)
            )
            logger.info(f"Thesis saved for user {user_id}: {thesis[:50]}...")
    
    def save_theses(self, user_id: int, theses: List[str]):
        """Сохранить несколько тезисов в БД"""
        for thesis in theses:
            self.save_thesis(user_id, thesis)
    
    def get_theses(self, user_id: int, limit: int = 10) -> List[Dict]:
        """Получить последние тезисы пользователя"""
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT thesis, created_at 
                FROM theses 
                WHERE user_id = ? 
                ORDER BY created_at DESC 
                LIMIT ?
            """, (user_id, limit))
            return [{"thesis": row["thesis"], "created_at": row["created_at"]} 
                    for row in cursor.fetchall()]
    
    def search_theses(self, user_id: int, keyword: str) -> List[str]:
        """Поиск тезисов по ключевым словам (для RAG)"""
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT thesis 
                FROM theses 
                WHERE user_id = ? AND thesis LIKE ?
                ORDER BY created_at DESC 
                LIMIT 5
            """, (user_id, f"%{keyword}%"))
            return [row["thesis"] for row in cursor.fetchall()]
    
    def clear_user_data(self, user_id: int):
        """Очистить все тезисы пользователя"""
        with self.get_connection() as conn:
            conn.execute("DELETE FROM theses WHERE user_id = ?", (user_id,))
            logger.info(f"All theses cleared for user {user_id}")