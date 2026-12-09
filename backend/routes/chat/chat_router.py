import json
from fastapi import APIRouter, HTTPException, Query, Depends, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel

from backend.core import state
from backend.auth.dependencies import get_current_user, rate_limiter
from backend.monitoring.metrics import metrics_collector

router = APIRouter(prefix="/api", tags=["chat"])


@router.get("/health")
async def health_check():
    """Health check sin autenticación"""
    if not state.rag_service:
        raise HTTPException(status_code=503, detail="RAG not initialized")

    return {
        "status": "healthy",
        "rag_initialized": True,
        "stats": state.rag_service.get_stats()
    }


@router.get("/user/info")
async def get_user_info(user: dict = Depends(get_current_user)):
    """
    Retorna info del usuario actual (útil para mostrar en UI)
    """
    remaining = rate_limiter.get_remaining(user["id"], user["rate_limit"])
    
    return {
        "type": user["type"],
        "rate_limit": user["rate_limit"],
        "remaining_requests": remaining,
        "features": user["features"]
    }


@router.post("/ask")
async def ask_endpoint(
    question: str,
    use_reranker: bool = True,
    user: dict = Depends(get_current_user)
):
    """Endpoint normal (sin streaming) con rate limiting"""
    
    # ✅ Usar la instancia rate_limiter (minúsculas)
    rate_limiter.check_limit(user["id"], user["rate_limit"])
    
    if not state.rag_service:
        raise HTTPException(status_code=503, detail="RAG not initialized")

    print(f"📊 [{user['type']}] User: {user['id']} | Question: {question[:50]}...")

    answer = await run_in_threadpool(
        state.rag_service.ask,
        question,
        False,
        use_reranker
    )

    return {
        "answer": answer,
        "user_type": user["type"],
        "remaining_requests": rate_limiter.get_remaining(user["id"], user["rate_limit"])
    }


@router.post("/ask/streaming")
async def ask_streaming_endpoint(
    question: str = Query(..., description="La pregunta a realizar"),
    use_reranker: bool = Query(True, description="Usar reranker"),
    user: dict = Depends(get_current_user)
):
    """
    Endpoint de streaming para preguntas RAG con rate limiting
    
    - Usuarios autenticados: 100 requests/hora
    - Usuarios anónimos: 10 requests/hora
    """
    
    # ✅ Usar la instancia rate_limiter (minúsculas)
    rate_limiter.check_limit(user["id"], user["rate_limit"])
    
    if not state.rag_service:
        raise HTTPException(status_code=503, detail="RAG service not initialized")
    
    if not question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    
    print(f"📊 [{user['type']}] User: {user['id']} | Question: {question[:50]}...")
    
    try:
        generator = await run_in_threadpool(
            state.rag_service.ask,
            question,
            stream=True,
            use_reranker=use_reranker
        )
        
        remaining = rate_limiter.get_remaining(user["id"], user["rate_limit"])
        
        return StreamingResponse(
            generator,
            media_type="text/plain; charset=utf-8",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
                "X-User-Type": user["type"],
                "X-Rate-Limit-Remaining": str(remaining)
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/search")
async def search_endpoint(
    question: str,
    top_k: int = 5,
    user: dict = Depends(get_current_user)
):
    """Search endpoint con rate limiting"""
    
    # ✅ Usar la instancia rate_limiter (minúsculas)
    rate_limiter.check_limit(user["id"], user["rate_limit"])
    
    if not state.rag_service:
        raise HTTPException(status_code=503, detail="RAG not initialized")

    print(f"📊 [{user['type']}] Search: {question[:50]}...")

    docs = await run_in_threadpool(
        state.rag_service.search_only,
        question,
        top_k
    )

    return {
        "results": docs,
        "user_type": user["type"]
    }


@router.post("/reload")
async def reload_sources(user: dict = Depends(get_current_user)):
    """
    Reload sources - solo para usuarios autenticados
    """
    
    if user["type"] != "authenticated":
        raise HTTPException(
            status_code=403,
            detail="Esta función requiere autenticación"
        )
    
    if not state.rag_service:
        raise HTTPException(status_code=503, detail="RAG not initialized")

    raise HTTPException(
        status_code=501,
        detail="Recarga en caliente no disponible. Reinicia la API para cargar las fuentes.",
    )


@router.get("/stats")
async def stats():
    """Stats públicos (sin auth ni rate limiting)"""
    if not state.rag_service:
        raise HTTPException(status_code=503, detail="RAG not initialized")

    return state.rag_service.get_stats()

from backend.monitoring.metrics import metrics_collector

@router.get("/metrics")
async def get_metrics(
    period: int = Query(60, description="Periodo en minutos"),
    user: dict = Depends(get_current_user)
):
    """
    Obtiene métricas del sistema
    
    - period: últimos N minutos (default: 60)
    """
    
    # Solo usuarios autenticados pueden ver métricas detalladas
    if user["type"] != "authenticated":
        # Usuarios anónimos solo ven métricas básicas
        return {
            "message": "Métricas básicas disponibles",
            "total_requests": metrics_collector.total_requests,
            "note": "Inicia sesión para ver métricas detalladas"
        }
    
    return {
        "period_stats": metrics_collector.get_stats(last_minutes=period),
        "all_time_stats": metrics_collector.get_all_time_stats(),
        "rag_stats": state.rag_service.get_stats() if state.rag_service else None
    }


@router.get("/metrics/recent")
async def get_recent_requests(
    limit: int = Query(20, le=100),
    user: dict = Depends(get_current_user)
):
    """
    Obtiene requests recientes (útil para debugging)
    Solo para usuarios autenticados
    """
    
    if user["type"] != "authenticated":
        raise HTTPException(
            status_code=403,
            detail="Debes estar autenticado para ver esta información"
        )
    
    return {
        "recent_requests": metrics_collector.get_recent_requests(limit=limit)
    }

@router.get("/dashboard", response_class=HTMLResponse)
async def metrics_dashboard():
    """Dashboard visual de métricas"""
    stats = metrics_collector.get_stats(last_minutes=60)
    rag_stats = state.rag_service.get_stats() if state.rag_service else {}
    
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>RAG Metrics Dashboard</title>
        <style>
            body {{ font-family: Arial; padding: 20px; background: #1a1a1a; color: #fff; }}
            .metric {{ background: #2a2a2a; padding: 20px; margin: 10px; border-radius: 8px; }}
            .metric h3 {{ margin: 0 0 10px 0; color: #60a5fa; }}
            .value {{ font-size: 32px; font-weight: bold; }}
            .label {{ color: #9ca3af; font-size: 14px; }}
        </style>
    </head>
    <body>
        <h1>🚀 RAG System Metrics</h1>
        
        <div class="metric">
            <h3>Requests (Last Hour)</h3>
            <div class="value">{stats['total_requests']}</div>
            <div class="label">Success Rate: {stats['success_rate']}%</div>
        </div>
        
        <div class="metric">
            <h3>Average Latency</h3>
            <div class="value">{stats['avg_latency_ms']:.0f}ms</div>
        </div>
        
        <div class="metric">
            <h3>RAG Performance</h3>
            <div class="value">{rag_stats.get('total_queries', 0)}</div>
            <div class="label">Total Queries Processed</div>
            <div class="label">Avg Response: {rag_stats.get('avg_response_time_ms', 0):.0f}ms</div>
        </div>
    </body>
    </html>
    """
    return html
