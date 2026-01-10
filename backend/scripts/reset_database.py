import asyncio
from backend.database.mongodb.connection import clear_collection, init_db

async def reset_database():
    """Limpia todas las colecciones y reinicializa"""
    print("⚠️ ADVERTENCIA: Esto eliminará TODOS los datos!")
    confirm = input("¿Estás seguro? (escribe 'SI' para confirmar): ")
    
    if confirm == "SI":
        await clear_collection("conversations")
        await clear_collection("users")
        await clear_collection("sessions")
        await init_db()
        print("✅ Base de datos reseteada!")
    else:
        print("❌ Operación cancelada")

if __name__ == "__main__":
    asyncio.run(reset_database())