
import { ExternalLink, FileText, Globe } from "lucide-react";
import type { SearchResult } from "../../types/api";

interface SourceCardProps {
  source: SearchResult;
  citationId?: string;
}

export default function SourceCard({
  source,
  citationId,
}: SourceCardProps) {
  return (
    <article
      className="source-card"
      id={citationId ? `citation-${citationId}` : undefined}
      tabIndex={citationId ? -1 : undefined}
    >
      <div className="source-card-heading">
        <div className="document-icon">
          {source.source_type === "url" ? (
            <Globe size={20} />
          ) : (
            <FileText size={20} />
          )}
        </div>

        <div className="document-info">
          <h3>
            {citationId && (
              <span className="source-label">
                [{citationId}]
              </span>
            )}
            {source.title}
          </h3>

          <div className="document-meta">
            <span>
              {source.source_type === "url"
                ? "Website"
                : "Text"}
            </span>

            <span>
              Chunk {source.chunk_index + 1}
            </span>
          </div>
        </div>

        <div className="similarity-score">
          <span>Similarity</span>
          <strong>{source.score.toFixed(3)}</strong>
        </div>
      </div>

      <p className="source-content">
        {source.content}
      </p>

      {source.source_url && (
        <a
          href={source.source_url}
          target="_blank"
          rel="noopener noreferrer"
          className="source-link"
        >
          Open original source
          <ExternalLink size={14} />
        </a>
      )}
    </article>
  );
}
