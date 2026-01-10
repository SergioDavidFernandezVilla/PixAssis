//TYPES
import { API_CHAT_URL_WITH_STREAM } from "@/utils/chat/API_CHAT";
import { API_URL_HOME } from "@/utils/fetch/API";

// LIBRERIAS
import { useSession } from "next-auth/react";
import { useState } from "react";
import { APIFetchStream } from "../API/useFetchStream";

interface StreamMessage {
  type: "status" | "chunk" | "done" | "error";
  content?: string;
  full?: string;
  message?: string;
}

export function useRAGStream() {
  const [answer, setAnswer] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");

  const askQuestion = async (question: string) => {
    setIsLoading(true);
    setAnswer("");
    setError("");

    try {
      const response = await fetch(
        `http://localhost:8000/api/ask/streaming?question=${encodeURIComponent(
          question
        )}&use_reranker=true`,
        {
          method: "POST",
          headers: {
            Accept: "text/plain",
          },
        }
      );

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const reader = response.body?.getReader();
      if (!reader) throw new Error("No se pudo obtener el reader del stream");

      const decoder = new TextDecoder();

      while (true) {
        const { done, value } = await reader.read();

        if (done) {
          setIsLoading(false);
          break;
        }

        const chunk = decoder.decode(value, { stream: true });
        setAnswer((prev) => prev + chunk);
      }
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : "Error desconocido";
      setError(errorMsg);
      setIsLoading(false);
      console.error("Error en streaming:", err);
    }
  };

  return {
    answer,
    isLoading,
    error,
    askQuestion,
  };
}
