"""
Middleware para tracking automático de métricas
"""

from urllib import request
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
import time
from backend.monitoring.metrics import metrics_collector


class MetricsMiddleware(BaseHTTPMiddleware):
    """
    Middleware que registra todas las requests automáticamente
    """
    
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()

        try:
            response = await call_next(request)
            status_code = response.status_code
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000

            metrics_collector.record_request(
                endpoint=request.url.path,
                method=request.method,
                user_type="unknown",
                user_id=getattr(request.state, "user_id", "unknown"),
                status_code=500,
                duration_ms=duration_ms,
                error=str(e)
            )
            raise

        duration_ms = (time.time() - start_time) * 1000

        metrics_collector.record_request(
            endpoint=request.url.path,
            method=request.method,
            user_type=response.headers.get("X-User-Type", "unknown"),
            user_id=getattr(request.state, "user_id", "unknown"),
            status_code=status_code,
            duration_ms=duration_ms
        )

        response.headers["X-Response-Time"] = f"{duration_ms:.2f}ms"
        return response
