import { useCallback, useEffect, useState } from "react";
import Header from "./components/Header";
import ChatWindow from "./components/ChatWindow";
import ChatInput from "./components/ChatInput";
import ErrorMessage from "./components/ErrorMessage";
import SuggestedQuestions from "./components/SuggestedQuestions";
import {
  checkBackendHealth,
  generateConversationId,
  sendChatMessage,
} from "./services/api";
import "./App.css";

export default function App() {
  const [messages, setMessages] = useState([]);
  const [conversationId, setConversationId] = useState(() =>
    generateConversationId()
  );
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");
  const [backendStatus, setBackendStatus] = useState("checking");
  const [chunkCount, setChunkCount] = useState(null);

  useEffect(() => {
    let active = true;
    checkBackendHealth()
      .then((health) => {
        if (!active) return;
        setBackendStatus("online");
        if (typeof health.total_chunks === "number") {
          setChunkCount(health.total_chunks);
        }
      })
      .catch(() => {
        if (!active) return;
        setBackendStatus("offline");
      });
    return () => {
      active = false;
    };
  }, []);

  const handleSend = useCallback(
    async (question) => {
      const trimmed = question.trim();
      if (!trimmed || isLoading) return;

      setError("");

      const userMessage = {
        id: `user-${Date.now()}`,
        role: "user",
        content: trimmed,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, userMessage]);
      setIsLoading(true);

      try {
        const data = await sendChatMessage(trimmed, conversationId);
        setBackendStatus("online");

        if (data.conversation_id) {
          setConversationId(data.conversation_id);
        }

        const assistantMessage = {
          id: `assistant-${Date.now()}`,
          role: "assistant",
          content: data.answer,
          sources: Array.isArray(data.sources) ? data.sources : [],
          grounded: Boolean(data.grounded),
          timestamp: new Date(),
        };
        setMessages((prev) => [...prev, assistantMessage]);
      } catch (err) {
        const msg =
          err instanceof Error
            ? err.message
            : "Something went wrong while fetching a response.";
        setError(msg);
        if (msg.toLowerCase().includes("unable to reach")) {
          setBackendStatus("offline");
        }
      } finally {
        setIsLoading(false);
      }
    },
    [conversationId, isLoading]
  );

  const handleReset = useCallback(() => {
    setMessages([]);
    setError("");
    setIsLoading(false);
    setConversationId(generateConversationId());
  }, []);

  const handleValidationError = useCallback((msg) => {
    if (!msg) setError("");
  }, []);

  return (
    <div className="app-shell">
      <div className="chat-container">
        <Header
          status={backendStatus}
          chunkCount={chunkCount}
          onReset={handleReset}
          hasMessages={messages.length > 0 || Boolean(error)}
        />

        <ChatWindow
          messages={messages}
          isLoading={isLoading}
          onSelectSuggestion={handleSend}
        />

        <div className="composer-dock">
          {messages.length > 0 && (
            <SuggestedQuestions
              onSelect={handleSend}
              disabled={isLoading}
              compact
            />
          )}
          <ErrorMessage message={error} onDismiss={() => setError("")} />
          <ChatInput
            onSend={handleSend}
            isLoading={isLoading}
            onValidationError={handleValidationError}
          />
        </div>
      </div>
    </div>
  );
}
