"use client";

//TYPES
import { Conversation } from "@/types/chat";

// LIBRERIAS
import { useSession } from "next-auth/react";

//COMPONENTS
import UserPerfilComponent from "../perfil_user/UserPerfilComponent";

// API
import { API_DELETE_CONVERSATIONS, API_URL_HOME } from "@/utils/fetch/API";

// HOOKS
import { useRAGStream } from "@/app/hooks/chat/useRAGStream";

interface SideBarProps {
  currentConversationId: string | null;
  setCurrentConversationId: (id: string | null) => void;
  setInputValue: (value: string) => void;
  conversations: Conversation[];
  setConversations: React.Dispatch<React.SetStateAction<Conversation[]>>;
}

export default function SideBarComponent({
  currentConversationId,
  setCurrentConversationId,
  setInputValue,
  conversations,
  setConversations,
}: SideBarProps) {
  const { data: session } = useSession();
  const { setError, setIsLoading } = useRAGStream();

  const handleNewChat = () => {
    setCurrentConversationId(null);
    setInputValue("");
  };

  const handleSelectConversation = (conversationId: string) => {
    setCurrentConversationId(conversationId);
  };

  const handleDeleteConversation = (
    conversationId: string,
    e: React.MouseEvent
  ) => {
    e.stopPropagation(); // Evitar que seleccione la conversación

    setConversations((prev) =>
      prev.filter((conv) => conv.id !== conversationId)
    );

    if (currentConversationId === conversationId) {
      setCurrentConversationId(null);
    }
  };

  const all_delete_converstions = async () => {
    const userID = session?.user?.id || "anonymous";

    try {
      const response = await fetch(
        `${API_URL_HOME}${API_DELETE_CONVERSATIONS}${userID}`,
        {
          method: "DELETE",
        }
      );

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`Error ${response.status}: ${errorText}`);
      }

      return response;
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error desconocido");
      setIsLoading(false);
    }
  };

  const handleClearAllHistory = () => {
    if (confirm("¿Estás seguro de que quieres eliminar todo el historial?")) {
      setConversations([]);
      setCurrentConversationId(null);
      all_delete_converstions();
      // Si usas localStorage (aunque no deberías en artifacts)
      if (typeof window !== "undefined") {
        localStorage.removeItem("pixassis_conversations");
      }
    }
  };

  return (
    <aside className="w-64 bg-zinc-800 border-r border-zinc-700 flex flex-col">
      <nav className="space-y-2 flex-1 overflow-y-auto p-4 ">
        <button
          onClick={handleNewChat}
          className="block w-full px-4 py-3 bg-blue-600 hover:bg-blue-700 rounded-lg transition-colors text-center font-medium"
        >
          + Nuevo Chat
        </button>

        {/* 🆕 Lista de conversaciones */}
        <div className="mt-4 space-y-2">
          <div className="flex items-center justify-between px-2 py-1">
            <h3 className="text-xs font-semibold text-zinc-400 uppercase">
              Historial ({conversations.length})
            </h3>
            {conversations.length > 0 && (
              <button
                onClick={handleClearAllHistory}
                className="text-xs text-red-400 hover:text-red-300"
                title="Borrar todo"
              >
                🗑️
              </button>
            )}
          </div>

          {conversations.length === 0 ? (
            <p className="text-xs text-zinc-500 text-center py-4">
              No hay conversaciones
            </p>
          ) : (
            conversations.map((conv) => (
              <div
                key={conv.id}
                onClick={() => handleSelectConversation(conv.id)}
                className={`group relative px-3 py-2 rounded-lg cursor-pointer transition-colors ${
                  currentConversationId === conv.id
                    ? "bg-zinc-700 border border-zinc-600"
                    : "bg-zinc-800 hover:bg-zinc-700"
                }`}
              >
                <p className="text-sm truncate pr-6">{conv.title}</p>
                <p className="text-xs text-zinc-500 mt-1">
                  {conv.messages.length} mensajes
                </p>

                {/* Botón de eliminar */}
                <button
                  onClick={(e) => handleDeleteConversation(conv.id, e)}
                  className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 text-red-400 hover:text-red-300 transition-opacity"
                  title="Eliminar conversación"
                >
                  ✕
                </button>
              </div>
            ))
          )}
        </div>
      </nav>

      {/* Perfil de usuario */}
      <div>
        {session?.user && (
          <UserPerfilComponent
            name={session.user.name || "Usuario"}
            email={session.user.email || undefined}
            image={session.user.image || undefined}
          />
        )}
      </div>
    </aside>
  );
}
