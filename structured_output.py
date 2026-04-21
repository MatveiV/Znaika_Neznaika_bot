from pydantic import BaseModel
from typing import List

class ThesisResponse(BaseModel):
    """Структурированный ответ от LLM с тезисами и сообщением"""
    theses: List[str]
    message: str