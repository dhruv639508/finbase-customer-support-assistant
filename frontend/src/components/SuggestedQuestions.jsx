import { SUGGESTED_QUESTIONS } from "../utils/constants";

export default function SuggestedQuestions({ onSelect, disabled = false, compact = false }) {
  return (
    <section
      className={`suggested-section ${compact ? "suggested-compact" : ""}`}
      aria-label="Suggested questions"
    >
      <p className="suggested-heading">
        {compact ? "Quick topics" : "Ask about any FinBase product or policy"}
      </p>
      <div className="suggested-grid">
        {SUGGESTED_QUESTIONS.map((item) => (
          <button
            key={item.id}
            type="button"
            className={`suggested-card accent-${item.accent}`}
            onClick={() => onSelect(item.question)}
            disabled={disabled}
          >
            <span className="suggested-category">{item.category}</span>
            {!compact && <span className="suggested-text">{item.question}</span>}
          </button>
        ))}
      </div>
    </section>
  );
}
