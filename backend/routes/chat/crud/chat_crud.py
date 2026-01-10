from fastapi import APIRouter, HTTPException
from backend.database.mongodb.services.collections.conversations import func_delete_conversation_by_id, get_conversations_stats, get_user_conversations

router = APIRouter(prefix="/api", tags=["chat-crud"])

@router.get("/conversations/{user_id}")
async def get_conversations(user_id:str, limit: int = 50, skip: int = 0):
    """Obtiene el historial de las conversaciones de un usuario"""
    conversations = await get_user_conversations(user_id, limit, skip)
    return {"conversations": conversations, "count": len(conversations)}

@router.delete("/conversations/{user_id}")
async def delete_all_conversations_by_user_id(user_id: str):
    """Eliminar todas las conversaciones de un usuario"""
    try:
        deleted_count = await func_delete_conversation_by_id(user_id)
        
        if deleted_count > 0:
            return {
                "success": True,
                "message": f"✅ Se eliminaron {deleted_count} conversaciones",
                "deleted_count": deleted_count
            }
        else:
            return {
                "success": False,
                "message": "⚠️ No se encontraron conversaciones para eliminar",
                "deleted_count": 0
            }
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error al eliminar conversaciones: {str(e)}"
        )
        
@router.delete("/conversation/{user_id}")
async def delete_conversation_by_id(conversation_id:str, user_id:str):
    try:
        deleted_count = await func_delete_conversation_by_id(conversation_id, user_id)
        if deleted_count > 0:
            return {
                "success": True,
                "message": f"✅ Se elimino {conversation_id} conversacion",
                "deleted_count": deleted_count
            }
        else:
            return {
                "success": False,
                "message": "⚠️ No se encontro ninguna conversaion para eliminar",
                "deleted_count": 0
            }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error al eliminar conversacion: {str(e)}"
        )

@router.get("/conversations/{user_id}/stats")
async def get_stats(user_id:str):
    """Obtiene estadisticas de conversaciones"""
    stats = await get_conversations_stats(user_id)
    return stats
