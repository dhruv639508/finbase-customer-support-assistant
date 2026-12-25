import { useEffect, useRef } from "react";
import ChatMessage from "./ChatMessage";
import LoadingIndicator from "./LoadingIndicator";
import SuggestedQuestions from "./SuggestedQuestions";

export default function ChatWindow({
  messages,
  isLoading,
  onSelectSuggestion,
}) {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, isLoading]);

  const isEmpty = messages.length === 0 && !isLoading;

  return (
    <main className="chat-window" aria-label="Conversation">
      {isEmpty ? (
        <div className="welcome-view">
          <div className="welcome-hero">
            <div className="welcome-badge">AI Knowledge Base Assistant</div>
            <h2>How can we help you today?</h2>
            <p>
              Get accurate, policy-grounded answers on Fixed Deposits, UPI,
              Credit Cards, Savings Accounts, Personal Loans, and KYC—with
              verified document citations on every reply.
            </p>
          </div>
          <SuggestedQuestions
            onSelect={onSelectSuggestion}
            disabled={isLoading}
          />
        </div>
      ) : (
        <div className="messages-list">
          {messages.map((msg) => (
            <ChatMessage key={msg.id} message={msg} />
          ))}
          {isLoading && <LoadingIndicator />}
          <div ref={bottomRef} />
        </div>
      )}
    </main>
  );
}
