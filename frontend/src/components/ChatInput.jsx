import { useRef, useState } from "react";

export default function ChatInput({ onSend, isLoading, onValidationError }) {
  const [value, setValue] = useState("");
  const [localError, setLocalError] = useState("");
  const textareaRef = useRef(null);

  const submitQuestion = () => {
    const trimmed = value.trim();
    if (!trimmed) {
      const msg = "Please enter a question before sending.";
      setLocalError(msg);
      onValidationError?.(msg);
      textareaRef.current?.focus();
      return;
    }
    if (isLoading) return;

    setLocalError("");
    onValidationError?.("");
    onSend(trimmed);
    setValue("");
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    submitQuestion();
  };

  const handleKeyDown = (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      submitQuestion();
    }
  };

  const handleChange = (event) => {
    setValue(event.target.value);
    if (localError && event.target.value.trim()) {
      setLocalError("");
      onValidationError?.("");
    }
    // Auto-grow textarea cleanly up to max height
    const el = event.target;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 130)}px`;
  };

  return (
    <form className="chat-input-wrapper" onSubmit={handleSubmit} noValidate>
      <div className={`chat-input-box ${localError ? "has-error" : ""}`}>
        <textarea
          ref={textareaRef}
          rows={1}
          value={value}
          onChange={handleChange}
          onKeyDown={handleKeyDown}
          placeholder="Ask about FD rates, UPI limits, credit cards, loans, or KYC…"
          aria-label="Ask a customer support question"
          disabled={isLoading}
          maxLength={2000}
        />
        <button
          type="submit"
          className="send-btn"
          disabled={isLoading}
          aria-label="Send message"
        >
          <span>Send</span>
          <svg
            width="16"
            height="16"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2.2"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <line x1="22" y1="2" x2="11" y2="13" />
            <polygon points="22 2 15 22 11 13 2 9 22 2" />
          </svg>
        </button>
      </div>
      <div className="input-hint-row">
        {localError ? (
          <span className="inline-validation-error" role="alert">
            {localError}
          </span>
        ) : (
          <span className="input-hint">
            Answers are grounded strictly in FinBase PDFs · Press Enter to send, Shift+Enter for newline
          </span>
        )}
      </div>
    </form>
  );
}
