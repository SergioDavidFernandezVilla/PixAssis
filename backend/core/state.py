from typing import Optional
from system_RAG.services.llm_user.rag_user import RAGService

# 🔥 Estado global compartido
rag_service: Optional[RAGService] = None