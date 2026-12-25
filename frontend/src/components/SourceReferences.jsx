import { useState } from "react";
import { formatCategoryLabel } from "../utils/constants";

export default function SourceReferences({ sources = [], grounded = true }) {
  const [expandedIndex, setExpandedIndex] = useState(null);

  if (!grounded) {
    return (
      <div className="ungrounded-notice" role="note">
        <svg
          width="16"
          height="16"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <circle cx="12" cy="12" r="10" />
          <line x1="12" y1="8" x2="12" y2="12" />
          <line x1="12" y1="16" x2="12.01" y2="16" />
        </svg>
        <div>
          <strong>Not found in knowledge base</strong>
          <p>
            No matching FinBase policy document contained enough verified
            information to answer this question.
          </p>
        </div>
      </div>
    );
  }

  if (!sources || sources.length === 0) {
    return null;
  }

  return (
    <div className="sources-container" aria-label="Source references">
      <div className="sources-header">
        <svg
          width="13"
          height="13"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2.2"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
          <polyline points="14 2 14 8 20 8" />
        </svg>
        <span>
          Verified Sources ({sources.length})
        </span>
      </div>

      <div className="sources-grid">
        {sources.map((src, idx) => {
          const isExpanded = expandedIndex === idx;
          const documentName = src.document || src.source || "Unknown document";
          const matchPct =
            typeof src.similarity_score === "number"
              ? `${Math.round(src.similarity_score * 100)}% match`
              : null;

          return (
            <div
              key={`${documentName}-${src.page}-${idx}`}
              className={`source-card ${isExpanded ? "is-expanded" : ""}`}
            >
              <button
                type="button"
                className="source-card-toggle"
                onClick={() => setExpandedIndex(isExpanded ? null : idx)}
                aria-expanded={isExpanded}
              >
                <div className="source-meta-top">
                  <span className="source-doc">{documentName}</span>
                  <span className="source-page">Page {src.page ?? "—"}</span>
                </div>
                <div className="source-section">{src.section || "General"}</div>
                <div className="source-meta-bottom">
                  <span className="source-category">
                    {formatCategoryLabel(src.category)}
                  </span>
                  {matchPct && <span className="source-score">{matchPct}</span>}
                </div>
              </button>

              {isExpanded && src.snippet && (
                <div className="source-snippet">
                  <p>{src.snippet}</p>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
