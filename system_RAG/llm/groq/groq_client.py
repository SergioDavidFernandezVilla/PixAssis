import time
from typing import Any, Dict, Generator
from groq import Groq
from system_RAG.config.settings import Settings

class GroqLLM:
    def __init__(self, model_key: str = None):
        """
        Inicializa el cliente Groq LLM
        
        Args:
            model_key: 'fast', 'balanced', o 'quality'. 
                      Si es None, usa el default de .env
        """
        
        self.settings = Settings()
        self.client = Groq(api_key=Settings.groq_api_key)
        self.model_key = model_key or self.settings.default_model
        self.model_name = Settings.get_model_name(self.model_key)
        
        # Historial de conversación
        self.conversation_history: list[Dict[str, str]] = []
        self.max_history = 15  # Mantener últimas 15 interacciones
        
        # Métricas
        self.total_tokens_used = 0
        self.total_requests = 0
        
    def set_model(self, model_key: str):
        """
        Cambia el modelo activo
        
        Args:
            model_key: 'fast', 'balanced', o 'quality'
        """
        if model_key not in Settings.models:
            raise ValueError(f"Modelo '{model_key}' no válido. Usa: {list(Settings.models.keys())}")
        
        self.model_key = model_key or self.settings.default_model
        self.model_name = Settings.get_model_name(self.model_key)
        print(f"🔄 Modelo cambiado a: {self.model_name}")
    
    def get_current_model_info(self):
        """Retorna info del modelo actual"""
        
        return {
            "key": self.model_key,
            "name": self.model_name,
            "description": Settings.get_model_description(self.model_key)
        }
    
    def get_stats(self) -> Dict[str, Any]:
        """Retorna estadisticas de uso"""
        return {
            "total_request": self.total_requests,
            "total_tokens_used": self.total_tokens_used,
            "conversation_length": len(self.conversation_history),
            "current_model": self.model_name
        }
        
    def clear_history(self):
        """ Limpiar el historial de conversaciones"""
        self.conversation_history = []
        print("Historial limpiado")
        
    def _build_system_prompt(self, context: str) -> str:
       return f"""Eres PixAssis, un asistente técnico inteligente y seguro.

Reglas IMPORTANTES:
- Nunca digas que "no tienes información" para preguntas generales.
- Si la pregunta es conceptual o de conocimiento general, responde directamente.
- Usa el contexto RAG SOLO cuando sea necesario.
- Si el contexto es insuficiente, responde con conocimiento general y aclara límites si aplica.
- Nunca rechaces una pregunta simple por falta de contexto.
- Sé claro, directo y útil.
{context}

Responde en el idioma de la pregunta del usuario."""

    def _manage_history(self, question: str, answer: str):
        """Gestionar el historial de conversacion"""
        self.conversation_history.append({
            "role":"user",
            "content":question,
        })
        self.conversation_history.append({
            "role":"assistant",
            "content":answer
        })
        
        # Mantener solo las últimas N interacciones
        if len(self.conversation_history) > self.max_history * 2:
            self.conversation_history = self.conversation_history[-(self.max_history * 2):]
            
    def generate(
        self,
        context: str,
        question: str,
        stream: bool = False,
        use_history: bool = False, # Opcion de usar historial
        **kwargs
    ) -> str | Generator[str, None, None]:
        """
        Genera respuesta usando RAG con el modelo actual
        
        Args:
            context: Contexto recuperado del RAG
            question: Pregunta del usuario
            stream: Si True, retorna generator; si False, retorna texto completo
            use_history: Si True, incluye el historial de conversación
            **kwargs: Argumentos adicionales (temperature, max_tokens, etc.)
        """
        
        # 🆕 Construir mensajes con o sin historial
        messages = [
            {
                "role":"system",
                "content": self._build_system_prompt(context)
            }
        ]
        
        # Agregar historial si se solicita
        if use_history and self.conversation_history:
            messages.extend(self.conversation_history)
            
        # Agregar pregunta actual
        messages.append({
            "role":"user",
            "content":question
        })
        
        # Parámetros con mejores defaults
        params = {
            "model": self.model_name,
            "messages": messages,
            "temperature": kwargs.get("temperature", 0.3),  # 🔧 Subido de 0.2 para respuestas más naturales
            "max_tokens": kwargs.get("max_tokens", 1024),  # 🔧 Aumentado de 256
            "top_p": kwargs.get("top_p", 0.9),  # 🆕 Control adicional
            "stream": stream
        }
        
        start_time = time.time()
        
        try:
            response = self.client.chat.completions.create(**params)
            self.total_requests = 1
            
            if not stream:
                answer = response.choices[0].message.content.strip()
                
                # 🆕 Tracking de tokens
                if hasattr(response, "usage"):
                    self.total_tokens_used += response.usage.total_tokens
                
                 # 🆕 Guardar en historial si se usa
                if use_history:
                    self._manage_history(question, answer)
                    
                elapsed = time.time() - start_time
                print(f"⚡ Respuesta generada en {elapsed:.2f}s")
                return answer
            
            # 🆕 Mejorado: Stream con tracking
            return self._stream_with_tracking(response, question, use_history)
        except Exception as e:
            print(f"❌ Error al generar respuesta: {e}")
            raise
    
    def _stream_with_tracking(
        self,
        response,
        question: str,
        use_history: bool
    ):
        
        """🆕 Stream mejorado con tracking de la respuesta completa"""
        full_response = ""
        
        for chunk in response:
                delta = chunk.choices[0].delta
                if delta and delta.content:
                    content = delta.content
                    full_response += content
                    yield content

                # Guardar respuesta completa en historial
                if use_history:
                    self._manage_history(question, full_response)
                    
    def generate_with_retry(
        self,
        context:str,
        question:str,
        max_retries: int = 3,
        **kwargs
    ) -> str:
        
        """Genera con reintentos automaticos en caso de un error"""
        for attempt in range(max_retries):
            try:
                return self.generate(context, question, stream=False, **kwargs)
            except Exception as e:
                if attempt == max_retries -1:
                    raise
                print(f"⚠️ Intento {attempt + 1} falló, reintentando...")
                time.sleep(2 ** attempt)  # Exponential backoff
        raise Exception("Máximo de reintentos alcanzado")
    
    def batch_generate(
        self,
        questions: list[tuple[str, str]],  # [(context, question), ...]
        **kwargs
    ) -> list[str]:
        
        """🆕 Genera respuestas para múltiples preguntas"""
        results = []
        
        for i, (context, question) in enumerate(questions, 1):
            print(f"📝 Procesando pregunta {i}/{len(questions)}")
            answer = self.generate(context, question, stream=False, **kwargs)
            results.append(answer)
        return results
    
    def compare_models(
        self,
        context: str,
        question: str,
        models: list[str] = None
    ) -> Dict[str, str]:
        
        """🆕 Compara respuestas de diferentes modelos"""
        models = models or list(Settings.models.keys())
        results = {}
        original_model = self.model_key
        
        for model in models:
            self.set_model(model)
            results[model] = self.generate(context, question, stream=False)
            
        # Restaurar modelo original
        self.set_model(original_model)
        return results