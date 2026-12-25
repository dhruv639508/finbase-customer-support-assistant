export default function LoadingIndicator() {
  return (
    <div
      className="chat-message message-assistant"
      role="status"
      aria-live="polite"
      aria-label="Assistant is searching knowledge base and generating a response"
    >
      <div className="avatar avatar-assistant" aria-hidden="true">
        FB
      </div>
      <div className="message-column">
        <div className="message-bubble bubble-assistant loading-bubble">
          <div className="typing-dots" aria-hidden="true">
            <span />
            <span />
            <span />
          </div>
          <span className="loading-text">
            Searching FinBase policy documents…
          </span>
        </div>
      </div>
    </div>
  );
}
