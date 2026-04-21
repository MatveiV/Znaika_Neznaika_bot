from collections import defaultdict
from typing import List, Dict, Tuple
import logging

logger = logging.getLogger(__name__)

class ShortTermMemory:
    """Управление краткосрочной памятью (контекстом диалога)"""
    
    def __init__(self, max_history: int = 20):
        self.max_history = max_history
        # user_id -> list of (role, content)
        self.histories: Dict[int, List[Tuple[str, str]]] = defaultdict(list)
    
    def add_message(self, user_id: int, role: str, content: str):
        """Добавить сообщение в историю"""
        self.histories[user_id].append((role, content))
        # Ограничиваем размер истории
        if len(self.histories[user_id]) > self.max_history * 2:  # *2 потому что user + assistant
            self.histories[user_id] = self.histories[user_id][-self.max_history * 2:]
    
    def get_history(self, user_id: int) -> List[Dict[str, str]]:
        """Получить историю в формате для OpenAI API"""
        history = []
        for role, content in self.histories[user_id]:
            history.append({"role": role, "content": content})
        return history
    
    def clear_history(self, user_id: int):
        """Очистить историю пользователя"""
        if user_id in self.histories:
            self.histories[user_id] = []
            logger.info(f"History cleared for user {user_id}")
    
    def get_history_text(self, user_id: int) -> str:
        """Получить историю в текстовом виде (для отладки)"""
        lines = []
        for role, content in self.histories[user_id]:
            role_name = "Пользователь" if role == "user" else "Ассистент"
            lines.append(f"{role_name}: {content}")
        return "\n".join(lines)