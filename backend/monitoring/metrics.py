"""
Sistema de métricas para el API
Tracking de requests, latencia, errores, etc.
"""

from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict

import numpy as np


@dataclass
class RequestMetric:
    """Métrica de un request individual"""
    timestamp: datetime
    endpoint: str
    method: str
    user_type: str
    user_id: str
    status_code: int
    duration_ms: float
    question_length: Optional[int] = None
    response_length: Optional[int] = None
    error: Optional[str] = None


class MetricsCollector:
    """
    Colector de métricas del sistema
    En producción, esto se conectaría a Prometheus, DataDog, etc.
    """

    def __init__(self):
        self.requests: List[RequestMetric] = []
        self.max_history = 1000

        # Contadores globales
        self.total_requests = 0
        self.total_errors = 0
        self.requests_by_endpoint = defaultdict(int)
        self.requests_by_user_type = defaultdict(int)
        self.errors_by_endpoint = defaultdict(int)

    def record_request(
        self,
        endpoint: str,
        method: str,
        user_type: str,
        user_id: str,
        status_code: int,
        duration_ms: float,
        question_length: Optional[int] = None,
        response_length: Optional[int] = None,
        error: Optional[str] = None
    ):
        """Registra un request"""

        metric = RequestMetric(
            timestamp=datetime.now(),
            endpoint=endpoint,
            method=method,
            user_type=user_type,
            user_id=user_id,
            status_code=status_code,
            duration_ms=duration_ms,
            question_length=question_length,
            response_length=response_length,
            error=error
        )

        self.requests.append(metric)
        if len(self.requests) > self.max_history:
            self.requests.pop(0)

        # Contadores globales
        self.total_requests += 1
        self.requests_by_endpoint[endpoint] += 1
        self.requests_by_user_type[user_type] += 1

        if status_code >= 400:
            self.total_errors += 1
            self.errors_by_endpoint[endpoint] += 1

    def get_stats(self, last_minutes: int = 60) -> Dict:
        """Obtiene estadísticas de los últimos N minutos"""

        cutoff = datetime.now() - timedelta(minutes=last_minutes)
        recent = [r for r in self.requests if r.timestamp > cutoff]

        if not recent:
            return {
                "period_minutes": last_minutes,
                "total_requests": 0,
                "message": "No hay datos en este periodo"
            }

        total = len(recent)
        errors = sum(1 for r in recent if r.status_code >= 400)
        success_rate = ((total - errors) / total) * 100

        durations = [r.duration_ms for r in recent]

        # Latencias por endpoint (FILTRADAS POR PERIODO ✅)
        latencies_by_endpoint = defaultdict(list)
        for r in recent:
            latencies_by_endpoint[r.endpoint].append(r.duration_ms)

        avg_latencies = {
            endpoint: round(sum(vals) / len(vals), 2)
            for endpoint, vals in latencies_by_endpoint.items()
        }

        # Distribución por tipo de usuario
        user_type_distribution = defaultdict(int)
        for r in recent:
            user_type_distribution[r.user_type] += 1

        # Top endpoints
        endpoint_counts = defaultdict(int)
        for r in recent:
            endpoint_counts[r.endpoint] += 1

        top_endpoints = sorted(
            endpoint_counts.items(),
            key=lambda x: x[1],
            reverse=True
        )[:5]

        return {
            "period_minutes": last_minutes,
            "total_requests": total,
            "total_errors": errors,
            "success_rate": round(success_rate, 2),
            "error_rate": round(100 - success_rate, 2),
            "avg_latency_ms": round(sum(durations) / total, 2),
            "p95_latency_ms": round(float(np.percentile(durations, 95)), 2),
            "p99_latency_ms": round(float(np.percentile(durations, 99)), 2),
            "user_distribution": dict(user_type_distribution),
            "top_endpoints": [
                {"endpoint": e, "count": c} for e, c in top_endpoints
            ],
            "avg_latencies_by_endpoint": avg_latencies,
        }

    def get_all_time_stats(self) -> Dict:
        """Estadísticas globales"""
        return {
            "total_requests": self.total_requests,
            "total_errors": self.total_errors,
            "requests_by_endpoint": dict(self.requests_by_endpoint),
            "requests_by_user_type": dict(self.requests_by_user_type),
            "errors_by_endpoint": dict(self.errors_by_endpoint),
        }

    def get_recent_requests(self, limit: int = 20) -> List[Dict]:
        """Últimos N requests (debugging)"""
        recent = self.requests[-limit:]
        return [asdict(r) for r in reversed(recent)]


# Instancia global
metrics_collector = MetricsCollector()
