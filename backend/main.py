from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from backend.database.mongodb.connection import init_db
from backend.middleware.metrics_middleware import MetricsMiddleware
from system_RAG.services.llm_user.rag_user import RAGService
from backend.core import state


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("🚀 Iniciando PixAssis API...")
    await init_db()

    print("🧠 Inicializando RAG Service...")
    state.rag_service = RAGService()
    print("✅ RAG Service listo!")

    yield

    print("🛑 Cerrando PixAssis API")


app = FastAPI(
    title="PixAssis RAG API",
    description="API para sistema RAG con FastAPI",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from backend.routes.chat.chat_router import router as chat_router
from backend.routes.chat.crud.chat_crud import router as chat_crud

# ✅ Registrar middleware de métricas
app.add_middleware(MetricsMiddleware)

app.include_router(chat_router)
app.include_router(chat_crud)


@app.get("/")
async def root():
    return {
        "message": "🤖 PixAssis RAG API",
        "status": "online",
        "docs": "/docs"
    }


if __name__ == "__main__":
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
