from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional

from backend.database.mongodb.models.object_id import PyObjectId

class ConversationMessage(BaseModel):
    """Modelo de un mensaje individual"""
    role:str # user or assistant
    content:str
    timestamp: datetime = Field(default_factory=datetime.now)
    
class Conversation(BaseModel):
    """Modelo de una conversacion completa"""
    user_id:str
    question:str
    answer:str
    timestamp:datetime = Field(default_factory=datetime.now)
    session_id: Optional[str] = None
    
   # ✅ Metadata útil para análisis
    metadata: Optional[dict] = Field(default_factory=dict)
    # Ejemplo de metadata:
    # {
    #     "response_time_ms": 1234,
    #     "tokens_used": 150,
    #     "model": "gpt-4",
    #     "sources_retrieved": 3,
    #     "user_rating": 5,  # Si implementas ratings
    #     "ip_address": "192.168.1.1",  # Para analytics
    #     "user_agent": "Mozilla/5.0..."
    # }
    
    # ✅ TTL automático (eliminar después de X días)
    expires_at: Optional[datetime] = None  # MongoDB puede auto-eliminar
    
class ConversationInDB(Conversation):
    id: PyObjectId = Field(alias="_id")