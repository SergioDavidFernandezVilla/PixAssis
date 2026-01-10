from system_RAG.config.settings import Settings

def load_key():
    """Cargar key del token, sino tirar un error."""
    if not Settings.groq_api_key:
        raise RuntimeError("❌ GROQ_API_KEY no está definida en el .env")