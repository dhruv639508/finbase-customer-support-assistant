import SourceReferences from "./SourceReferences";
import { formatTime } from "../utils/constants";

function renderInlineFormatting(text) {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, i) => {
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return <strong key={i}>{part.slice(2, -2)}</strong>;
    }
    return <span key={i}>{part}</span>;
  });
}

function FormattedAnswer({ content }) {
  const lines = (content || "").split("\n");
  const blocks = [];
  let listItems = [];

  const flushList = (keySuffix) => {
    if (listItems.length > 0) {
      blocks.push(
        <ul key={`ul-${keySuffix}`} className="message-list">
          {listItems.map((item, idx) => (
            <li key={idx}>{renderInlineFormatting(item)}</li>
          ))}
        </ul>
      );
      listItems = [];
    }
  };

  lines.forEach((rawLine, idx) => {
    const line = rawLine.trim();
    if (!line) {
      flushList(idx);
      return;
    }

    const bulletMatch = line.match(/^(?:[*\-•]|\d+\.)\s+(.*)$/);
    if (bulletMatch) {
      listItems.push(bulletMatch[1]);
    } else {
      flushList(idx);
      blocks.push(
        <p key={`p-${idx}`} className="message-paragraph">
          {renderInlineFormatting(line)}
        </p>
      );
    }
  });

  flushList("end");
  return <div className="message-content">{blocks}</div>;
}

export default function ChatMessage({ message }) {
  const isUser = message.role === "user";

  return (
    <article
      className={`chat-message ${isUser ? "message-user" : "message-assistant"}`}
    >
      {!isUser && (
        <div className="avatar avatar-assistant" aria-hidden="true">
          FB
        </div>
      )}

      <div className="message-column">
        <div className={`message-bubble ${isUser ? "bubble-user" : "bubble-assistant"}`}>
          {isUser ? (
            <p className="message-paragraph">{message.content}</p>
          ) : (
            <FormattedAnswer content={message.content} />
          )}
        </div>

        {!isUser && (
          <SourceReferences
            sources={message.sources}
            grounded={message.grounded !== false}
          />
        )}

        <div className="message-meta">
          <span>{isUser ? "You" : "FinBase Assistant"}</span>
          {message.timestamp && (
            <>
              <span aria-hidden="true">·</span>
              <time dateTime={new Date(message.timestamp).toISOString()}>
                {formatTime(message.timestamp)}
              </time>
            </>
          )}
        </div>
      </div>

      {isUser && (
        <div className="avatar avatar-user" aria-hidden="true">
          You
        </div>
      )}
    </article>
  );
}
