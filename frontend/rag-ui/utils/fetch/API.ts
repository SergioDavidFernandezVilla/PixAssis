import { GetConversation } from "@/types/chat";

// API HOME
export const API_URL_HOME =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// API CONVERSATIONS
export const API_CONVERSATIONS = "/conversations/";
export const API_DELETE_CONVERSATIONS = `/api${API_CONVERSATIONS}`;
export const API_DELETE_CONVERSATIONS_BY_ID_USER_ID = ({
  user_id,
  conversation_id,
}: GetConversation): string => {
  return `${API_URL_HOME}${API_DELETE_CONVERSATIONS}${user_id}?conversation_id=${conversation_id}`;
};
