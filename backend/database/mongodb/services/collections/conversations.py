from typing import List, Optional
from backend.database.mongodb.connection import database as db
from backend.database.mongodb.models.conversation import Conversation, ConversationInDB
from bson import ObjectId

# Coleccion
collection = db["conversations"]

async def get_conversation(conversation_id: str):
    doc = await collection.find_one({"_id": ObjectId(conversation_id)})
    
    if not doc:
        return None

    doc["_id"] = str(doc["_id"])  # 👈 clave

    return ConversationInDB(**doc)

async def init_conversations_collection():
    """Inicializa la coleccion con idices"""
    try:
        # Indices para optimizar consultas
        await collection.create_index("user_id")
        await collection.create_index("timestamp")
        await collection.create_index([("user_id", 1), ("timestamp", -1)])
        await collection.create_index("session_id")
        print("✅ Índices creados para 'conversations'")
    except Exception as e:
        print(print(f"❌ Error creando índices: {e}"))

async def create_conversation(conversation: Conversation) -> Optional[str]:
    """
    Crea una nueva conversación
    
    Args:
        conversation: Objeto Conversation con los datos
        
    Returns:
        ID del documento creado o None si falla
    """
    try:
        result = await collection.insert_one(conversation.model_dump())
        print(f"💾 Conversación guardada: {result.inserted_id}")
        return str(result.inserted_id)
    except Exception as e:
        print(f"❌ Error guardando conversación: {e}")
        return None
    
async def get_user_conversations(
    user_id:str,
    limit: int = 50,
    skip: int = 0
) -> List[ConversationInDB]:
    """
    Obtiene las conversaciones de un usuario
    
    Args:
        user_id: ID del usuario
        limit: Número máximo de conversaciones a retornar
        skip: Número de conversaciones a saltar (paginación)
        
    Returns:
        Lista de conversaciones
    """
    try:
        cursor = collection.find({"user_id": user_id}) \
            .sort("timestamp", -1) \
            .skip(skip) \
            .limit(limit)
            
        conversations = await cursor.to_list(length=limit)
        return [ConversationInDB(**conv) for conv in conversations]
    except Exception as e:
        print(f"❌ Error obteniendo conversaciones: {e}")
        return []
    
async def get_conversation_by_id(conversation_id: str) -> Optional[ConversationInDB]:
    """
    Buscar la conversacion mediante el conversation_id 
    
    Args:
        conversation_id: ID de la conversación
        
    Returns:
        Obtiene la conversacion si existe dicha conversation_id
    """
    try:
        conversation = await collection.find_one({"_id": ObjectId(conversation_id)})
        return ConversationInDB(**conversation) if conversation else None
    except Exception as e:
        print(f"❌ Error obteniendo conversación: {e}")
        return None
    
async def func_delete_conversation_by_id(conversation_id:str, user_id:str) -> bool:
    """
    Elimina una conversación
    
    Args:
        conversation_id: ID de la conversación
        user_id: ID del usuario (para verificar propiedad)
        
    Returns:
        True si se eliminó correctamente
    """
    try:
        result = await collection.delete_one({
            "_id": ObjectId(conversation_id), 
            "user_id":user_id
        })
        return result.deleted_count > 0
    except Exception as e:
        print(f"❌ Error obteniendo conversación: {e}")
        return None

async def func_delete_all_conversations_by_userID(user_id:str) -> bool:
    """
    Elimina todas las conversaciones de un usuario
    
    Args:
        user_id: ID del usuario (para verificar propiedad)
        
    Returns:
        Número de conversaciones eliminadas (0 si no había ninguna o si hubo error)
    """
    
    try:
        result = await collection.delete_many({
            "user_id":user_id
        })
        deleted = result.deleted_count
        return deleted
    except Exception as e:
        print(f"❌ Error obteniendo conversación: {e}")
        return False
        
async def get_conversations_stats(user_id:str) -> dict:
    """
    Obtiene estadísticas de conversaciones de un usuario
    
    Returns:
        Diccionario con estadísticas
    """
    
    try:
        pipeline = [
            {"$match": {"user_id": user_id}},
            {"$group": {
                "_id": None,
                "total_conversations": {"$sum": 1},
                "total_questions": {"$sum": 1},
                "avg_answer_length": {"$avg": {"$strLenCP": "$answer"}},
            }}
        ]
        
        result = await collection.aggregate(pipeline).to_list(length=1)
        return result[0] if result else {}
    
    except Exception as e:
        print(f"❌ Error obteniendo estadísticas: {e}")
        return {}
    
async def search_conversations(user_id: str, query: str, limit: int = 10) -> List[ConversationInDB]:
    """
    Busca conversaciones por texto
    
    Args:
        user_id: ID del usuario
        query: Texto a buscar
        limit: Número máximo de resultados
        
    Returns:
        Lista de conversaciones que coinciden
    """
    try:
        # Búsqueda por texto en preguntas y respuestas
        cursor = collection.find({
            "user_id": user_id,
            "$or": [
                {"question": {"$regex": query, "$options": "i"}},
                {"answer": {"$regex": query, "$options": "i"}}
            ]
        }).sort("timestamp", -1).limit(limit)
        
        conversations = await cursor.to_list(length=limit)
        return [ConversationInDB(**conv) for conv in conversations]
    except Exception as e:
        print(f"❌ Error buscando conversaciones: {e}")
        return []