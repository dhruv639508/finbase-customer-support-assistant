const API_BASE_URL = (
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000"
).replace(/\/$/, "");

export function generateConversationId() {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `conv-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

/**
 * Send a customer support question to the FinBase FastAPI RAG backend.
 * @param {string} question
 * @param {string} conversationId
 * @returns {Promise<{ answer: string, sources: Array, grounded: boolean, conversation_id?: string }>}
 */
export async function sendChatMessage(question, conversationId) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}/api/chat`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        question,
        conversation_id: conversationId,
      }),
    });
  } catch {
    throw new Error(
      "Unable to reach the FinBase backend server. Please confirm FastAPI is running on http://127.0.0.1:8000."
    );
  }

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    const detail =
      data && typeof data.detail === "string"
        ? data.detail
        : `Request failed with status ${response.status}.`;
    throw new Error(detail);
  }

  return data;
}

/**
 * Check backend health and knowledge base chunk count.
 * @returns {Promise<{ status: string, total_chunks: number, sources: Record<string, number> }>}
 */
export async function checkBackendHealth() {
  const response = await fetch(`${API_BASE_URL}/api/health`);
  if (!response.ok) {
    throw new Error(`Health check failed (${response.status})`);
  }
  return response.json();
}
