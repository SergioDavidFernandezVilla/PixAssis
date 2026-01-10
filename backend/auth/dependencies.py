from fastapi import Depends, Header, HTTPException, Request
from typing import Optional
import time
from collections import defaultdict

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# RATE LIMITING SIMPLE (En memoria - para demo)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class SimpleRateLimiter:
    def __init__(self):
        self.requests = defaultdict(list)  # ⚠️ Era "request", debe ser "requests"
    
    def check_limit(self, identifier: str, limit: int, window: int = 3600):  # ⚠️ Era str, debe ser int
        """
        Args:
            identifier: IP o user_id
            limit: Número de requests permitidos
            window: Ventana de tiempo en segundos (default: 1 hora)
        """
        now = time.time()
        
        # Limpiar requests antiguos
        self.requests[identifier] = [
            req_time for req_time in self.requests[identifier]
            if now - req_time < window
        ]
        
        # Verificar límite
        if len(self.requests[identifier]) >= limit:
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit excedido. Máximo {limit} requests por hora."
            )
        
        # Registrar request
        self.requests[identifier].append(now)
    
    def get_remaining(self, identifier: str, limit: int) -> int:
        """Retorna requests restantes"""
        current = len(self.requests[identifier])
        return max(0, limit - current)

# Instancia global
rate_limiter = SimpleRateLimiter()

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# AUTH OPCIONAL
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def get_current_user(
    authorization: Optional[str] = Header(None),
    request: Request = None
) -> dict:
    """
    Retorna info del usuario (autenticado o anónimo)
    """
    # Usuario autenticado
    if authorization and authorization.startswith("Bearer "):
        try:
            token = authorization.replace("Bearer ", "")
            # Aquí validarías el token de NextAuth
            # user = validate_nextauth_token(token)
            
            # Por ahora, mock para demo:
            return {
                "id": "user_123",  # Extraído del token
                "type": "authenticated",
                "rate_limit": 100,  # 100 requests/hora
                "features": ["history", "advanced_search", "export"]
            }
        except Exception as e:
            print(f"⚠️ Token inválido: {e}")
            pass  # Continuar como anónimo
    
    # Usuario anónimo (identificado por IP)
    client_ip = request.client.host if request else "unknown"
    return {
        "id": f"anon_{client_ip}",
        "type": "anonymous",
        "rate_limit": 10,  # 10 requests/hora
        "features": []
    }