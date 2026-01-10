from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")
DB_NAME = os.getenv("DB_NAME")

if not MONGO_URI or not DB_NAME:
    raise RuntimeError("❌ Variables de entorno MONGO_URI o DB_NAME no definidas")

# ✅ Cliente y base de datos como variables globales exportables
client = AsyncIOMotorClient(MONGO_URI)
database = client[DB_NAME]  # ← Esta es la línea clave

async def ping_db():
    """Verifica conexión a MongoDB"""
    try:
        await database.command("ping")
        print("✅ Conectado exitosamente a MongoDB!")
        return True
    except Exception as e:
        print(f"❌ Error conectando a MongoDB: {e}")
        return False

async def close_db():
    """Cierra la conexión a MongoDB"""
    client.close()
    print("🔌 Conexión a MongoDB cerrada")

async def init_db():
    """Inicializa todas las colecciones"""
    print("🔧 Inicializando base de datos...")
    
    # ✅ Verificar conexión
    await ping_db()
    
    # ✅ Inicializar cada colección
    from backend.database.mongodb.services.collections.conversations import init_conversations_collection
    await init_conversations_collection()
    
    # Puedes agregar más colecciones aquí:
    # from backend.database.mongodb.collections.users import init_users_collection
    # await init_users_collection()
    
    print("✅ Base de datos inicializada!")

# ✅ Exportar explícitamente (opcional pero recomendado)
__all__ = ["client", "database", "ping_db", "close_db", "init_db"]