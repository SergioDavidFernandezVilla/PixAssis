"use client";

// HOOKS
import { useRAGStream } from "@/app/hooks/chat/useRAGStream";

// LIBRERIAS
import { useState, useEffect, useRef } from "react";
import { useSession } from "next-auth/react";
import { v4 as uuidv4 } from "uuid";

//TYPES
import { Conversation, Message } from "@/types/chat";

//COMPONENTS
import SideBarComponent from "../sidebar/SideBarComponent";

type StoredConversation = Omit<Conversation, "createdAt" | "updatedAt" | "messages"> & {
  createdAt: string;
  updatedAt: string;
  messages: (Omit<Message, "id" | "timestamp"> & { id?: string; timestamp: string })[];
};

const emptyMessages: Message[] = [];

export default function ChatInterfaceComponent() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [currentConversationId, setCurrentConversationId] = useState<
    string | null
  >(null);
  const [inputValue, setInputValue] = useState("");
  const { answer, isLoading, askQuestion } = useRAGStream();
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const { data: session, status: sessionStatus } = useSession();

  // Cargar conversaciones
  useEffect(() => {
    try {
      const saved = localStorage.getItem("pixassis_conversations");
      console.log("📦 LocalStorage raw:", saved);

      if (saved) {
        const parsed: StoredConversation[] = JSON.parse(saved);
        console.log("📦 Parsed conversations:", parsed);

        // Migrar IDs duplicados
        const migrated = parsed.map((conv) => ({
          ...conv,
          createdAt: new Date(conv.createdAt),
          updatedAt: new Date(conv.updatedAt),
          messages: conv.messages.map((msg, index) => ({
            ...msg,
            id: msg.id || `msg_${index}_${uuidv4()}`, // ✅ Asegurar ID único
            timestamp: new Date(msg.timestamp),
          })),
        }));

        // eslint-disable-next-line react-hooks/set-state-in-effect -- Browser storage is only readable after hydration.
        setConversations(migrated);
        if (migrated.length > 0) {
          setCurrentConversationId(migrated[0].id);
        }
      }
    } catch (err) {
      console.error("❌ Error cargando conversaciones:", err);
    }
  }, []);

  // Guardar conversaciones
  useEffect(() => {
    if (conversations.length > 0) {
      localStorage.setItem(
        "pixassis_conversations",
        JSON.stringify(conversations)
      );
      console.log("💾 Guardadas:", conversations.length, "conversaciones");
    }
  }, [conversations]);

  const currentConversation = conversations.find(
    (conv) => conv.id === currentConversationId
  );
  const messages = currentConversation?.messages ?? emptyMessages;

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, answer]);

  // Actualizar respuesta del asistente
  useEffect(() => {
    if (answer && currentConversationId) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- Copy the streamed answer into browser history.
      setConversations((prev) =>
        prev.map((conv) => {
          if (conv.id !== currentConversationId) return conv;

          const lastMessage = conv.messages[conv.messages.length - 1];

          if (lastMessage?.role === "assistant") {
            return {
              ...conv,
              messages: [
                ...conv.messages.slice(0, -1),
                { ...lastMessage, content: answer },
              ],
              updatedAt: new Date(),
            };
          }

          return {
            ...conv,
            messages: [
              ...conv.messages,
              {
                id: uuidv4(),
                role: "assistant",
                content: answer,
                timestamp: new Date(),
              },
            ],
            updatedAt: new Date(),
          };
        })
      );
    }
  }, [answer, currentConversationId]);

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!inputValue.trim() || isLoading) return;

    const userMessage: Message = {
      id: uuidv4(),
      role: "user",
      content: inputValue.trim(),
      timestamp: new Date(),
    };

    if (!currentConversationId) {
      const newConversation: Conversation = {
        id: `conv_${uuidv4()}`,
        title:
          inputValue.trim().slice(0, 50) +
          (inputValue.length > 50 ? "..." : ""),
        messages: [userMessage],
        createdAt: new Date(),
        updatedAt: new Date(),
      };

      setConversations((prev) => [newConversation, ...prev]);
      setCurrentConversationId(newConversation.id);
    } else {
      setConversations((prev) =>
        prev.map((conv) =>
          conv.id === currentConversationId
            ? {
                ...conv,
                messages: [...conv.messages, userMessage],
                updatedAt: new Date(),
              }
            : conv
        )
      );
    }

    setInputValue("");
    await askQuestion(userMessage.content);
  };

  if (sessionStatus === "loading") {
    return (
      <div className="min-h-screen bg-zinc-900 text-white flex items-center justify-center">
        <div className="text-center">
          <div className="text-6xl mb-4 animate-bounce">⏳</div>
          <p className="text-xl">Cargando sesión...</p>
          <p className="text-sm text-zinc-500 mt-2">Status: {sessionStatus}</p>
        </div>
      </div>
    );
  }

  if (sessionStatus === "unauthenticated" || !session?.user) {
    return (
      <div className="min-h-screen bg-zinc-900 text-white flex items-center justify-center">
        <div className="text-center">
          <div className="text-6xl mb-4">🔒</div>
          <p className="text-xl mb-2">No has iniciado sesión</p>
          <p className="text-sm text-zinc-500">
            Session status: {sessionStatus}
          </p>
          <button
            onClick={() => (window.location.href = "/api/auth/callback/google")}
            className="mt-4 px-6 py-2 bg-blue-600 rounded-lg hover:bg-blue-700"
          >
            Iniciar Sesión
          </button>
        </div>
      </div>
    );
  }

  console.log("✅ Renderizando interfaz principal");

  return (
    <main className="min-h-screen bg-zinc-900 text-white flex flex-col">
      <div className="flex h-screen">
        <SideBarComponent
          currentConversationId={currentConversationId}
          setCurrentConversationId={setCurrentConversationId}
          setInputValue={setInputValue}
          conversations={conversations}
          setConversations={setConversations}
        />

        <div className="flex-1 flex flex-col">
          <header className="border-b border-zinc-700 p-5">
            <h1 className="text-4xl font-bold">
              🤖 Demo Sistema RAG con Hybrid Search
            </h1>
            <p className="text-zinc-400 text-sm mt-2">
              {currentConversation
                ? `Conversación: ${currentConversation.title}`
                : "Selecciona o crea una conversación"}
            </p>
            {/* 🔍 DEBUG INFO */}
            <p className="text-xs text-zinc-600 mt-1">
              User: {session.user.email} | Conversaciones:{" "}
              {conversations.length} | Mensajes: {messages.length}
            </p>
          </header>

          <div className="flex-1 p-6 overflow-y-auto">
            {messages.length === 0 ? (
              <div className="flex flex-col items-center justify-center h-full text-zinc-500 space-y-4">
                <div className="text-6xl">💬</div>
                <p className="text-lg">Comienza una conversación...</p>
                <div className="grid grid-cols-2 gap-3 mt-6">
                  <button
                    onClick={() => setInputValue("¿Qué es RAG?")}
                    className="px-4 py-2 bg-zinc-800 hover:bg-zinc-700 rounded-lg text-sm"
                  >
                    ¿Qué es RAG?
                  </button>
                  <button
                    onClick={() => setInputValue("Explícame sobre IA")}
                    className="px-4 py-2 bg-zinc-800 hover:bg-zinc-700 rounded-lg text-sm"
                  >
                    Explícame sobre IA
                  </button>
                </div>
              </div>
            ) : (
              <div className="space-y-4 max-w-4xl mx-auto">
                {messages.map((message) => (
                  <div
                    key={message.id}
                    className={`rounded-lg p-4 ${
                      message.role === "user"
                        ? "bg-blue-600 ml-auto max-w-[80%]"
                        : "bg-zinc-800 border border-zinc-700"
                    }`}
                  >
                    <div className="flex items-center justify-between mb-2">
                      <p className="text-sm text-zinc-400">
                        {message.role === "user" ? "Tú" : "PixAssis"}
                      </p>
                      <p className="text-xs text-zinc-500">
                        {message.timestamp.toLocaleTimeString("es-MX", {
                          hour: "2-digit",
                          minute: "2-digit",
                        })}
                      </p>
                    </div>
                    <p className="whitespace-pre-wrap">{message.content}</p>
                  </div>
                ))}

                {status && (
                  <div className="bg-zinc-800 rounded-lg p-4 border border-zinc-700">
                    <p className="text-blue-400 animate-pulse">{status}</p>
                  </div>
                )}

                <div ref={messagesEndRef} />
              </div>
            )}
          </div>

          <div className="border-t border-zinc-700 p-6">
            <form
              onSubmit={handleSubmit}
              className="flex gap-3 max-w-4xl mx-auto"
            >
              <input
                type="text"
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                placeholder="Ingresar prompt..."
                disabled={isLoading}
                className="flex-1 px-4 py-3 bg-zinc-800 border border-zinc-700 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50"
              />
              <button
                type="submit"
                disabled={!inputValue.trim() || isLoading}
                className="px-6 py-3 bg-blue-600 hover:bg-blue-700 disabled:bg-zinc-700 rounded-lg font-medium min-w-[100px]"
              >
                {isLoading ? "⏳" : "Enviar"}
              </button>
            </form>
          </div>
        </div>
      </div>
    </main>
  );
}
