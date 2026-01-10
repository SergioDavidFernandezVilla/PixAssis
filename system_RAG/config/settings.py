from dataclasses import dataclass
from dotenv import load_dotenv
import os

load_dotenv()

@dataclass(frozen=True)
class Settings:
    groq_api_key: str = os.getenv("GROQ_API_KEY")
    default_model: str = os.getenv("DEFAULT_MODEL", "fast")
    MAX_RETRIES: int = int(os.getenv("MAX_RETRIES", 3))
    TIMEOUT = float(os.getenv("TIMEOUT", 30.0))
    DEBUG = os.getenv("DEBUG", "false").lower() == "true"

    models = {
        "fast": "llama-3.1-8b-instant",
        "balanced": "llama-3.3-70b-versatile",
        "quality": "openai/gpt-oss-120b",
    }
    
    model_descriptions = {
        "fast": "⚡ Rápido - Ideal para demos y pruebas (8B parámetros)",
        "balanced": "⚖️  Balanceado - Mejor calidad, velocidad decente (70B parámetros)",
        "quality": "🎯 Calidad - Máxima precisión con razonamiento (120B parámetros)"
    }
    
    @classmethod
    def get_model_name(cls, key: str = None) -> str:
        """Obtiene el nombre del modelo por clave"""
        key = key or cls.default_model
        return cls.models.get(key, cls.models["fast"])
    
    @classmethod
    def get_model_description(cls, key: str) -> str:
        """Obtiene la descripción del modelo"""
        return cls.model_descriptions.get(key, "Modelo desconocido")
    
    @classmethod
    def list_models(cls):
        """Lista todos los modelos disponibles"""
        return {k: {"name": v, "description": cls.model_descriptions[k]} 
                for k, v in cls.models.items()}