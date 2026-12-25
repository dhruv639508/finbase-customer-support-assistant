export default function Header({ status = "online", chunkCount = null, onReset, hasMessages }) {
  const isOffline = status === "offline";
  const isChecking = status === "checking";

  const statusLabel = isChecking
    ? "Connecting"
    : isOffline
      ? "Offline"
      : "Online";

  const statusClass = isChecking
    ? "status-badge status-checking"
    : isOffline
      ? "status-badge status-offline"
      : "status-badge status-online";

  return (
    <header className="app-header">
      <div className="header-brand">
        <div className="brand-logo" aria-hidden="true">
          <svg
            width="22"
            height="22"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2.2"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <path d="M12 2L3 7v6c0 5.55 3.84 10.74 9 12 5.16-1.26 9-6.45 9-12V7l-9-5z" />
            <path d="M9 12l2 2 4-4" />
          </svg>
        </div>
        <div className="brand-text">
          <div className="brand-title-row">
            <h1>FinBase Support Assistant</h1>
            <span className={statusClass} role="status" aria-live="polite">
              <span className="status-dot" />
              {statusLabel}
            </span>
          </div>
          <p className="brand-subtitle">
            Strictly grounded in official FinBase policy documents
            {typeof chunkCount === "number" && chunkCount > 0
              ? ` · ${chunkCount} verified policy chunks`
              : ""}
          </p>
        </div>
      </div>

      <div className="header-actions">
        <button
          type="button"
          className="reset-btn"
          onClick={onReset}
          disabled={!hasMessages}
          title="Start a new conversation with a fresh session ID"
        >
          <svg
            width="15"
            height="15"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <path d="M3 12a9 9 0 1 0 3-6.7L3 8" />
            <path d="M3 3v5h5" />
          </svg>
          <span>New Chat</span>
        </button>
      </div>
    </header>
  );
}
