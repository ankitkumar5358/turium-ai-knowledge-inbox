
import { useState } from "react";
import type { FormEvent } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  BrainCircuit,
  LoaderCircle,
  Send,
} from "lucide-react";

import { knowledgeApi } from "../../api/knowledge";
import SourceCard from "../../components/common/SourceCard";

export default function QueryPage() {
  const [query, setQuery] = useState("");

  const knowledgeState = useQuery({
  queryKey: ["knowledge", 1, 0],

  queryFn: ({ signal }) =>
    knowledgeApi.list(1, 0, signal),

  refetchInterval: (query) =>
    (query.state.data?.active_count ?? 0) > 0
      ? 2000
      : false,
});

const canAsk =
  (knowledgeState.data?.ready_count ?? 0) > 0;

  const queryMutation = useMutation({
    mutationFn: knowledgeApi.query,
  });

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!query.trim()) return;

    queryMutation.mutate({
      query: query.trim(),
      top_k: 3,
      min_score: 0.35,
    });
  }

  function focusCitation(citationId: string) {
    const element = document.getElementById(
      `citation-${citationId}`,
    );

    if (element) {
      element.focus({ preventScroll: true });
      element.scrollIntoView({
        block: "nearest",
        behavior: "smooth",
      });
    }
  }

  const response = queryMutation.data;

  return (
    <div className="query-page">
      <div className="page-heading">
        <div>
          <h1>Ask AI</h1>
          <p>Get answers grounded in your knowledge inbox.</p>
        </div>
      </div>

      <section className="query-panel">
        <form onSubmit={handleSubmit}>
          <label htmlFor="ai-query">
            Your question
          </label>

          <textarea
            id="ai-query"
            rows={4}
            maxLength={500}
            value={query}
            onChange={(event) =>
              setQuery(event.target.value)
            }
            placeholder="What is FastAPI and what features does it support?"
            required
          />
          
          {!knowledgeState.isPending &&
              !knowledgeState.isError &&
              !canAsk && (
                <p className="context-notice">
                  Add knowledge and wait for it to finish processing
                  before asking a question.
                </p>
              )}

            {knowledgeState.isError && (
              <p className="error-message" role="alert">
                Unable to verify knowledge availability.
              </p>
            )}

          <div className="form-actions">
            <button
              type="submit"
              className="primary-button"
             disabled={
                !query.trim() ||
                !canAsk ||
                queryMutation.isPending
              }
            >
              {queryMutation.isPending ? (
                <LoaderCircle
                  className="spinner"
                  size={18}
                />
              ) : (
                <Send size={18} />
              )}

              {queryMutation.isPending
                ? "Generating answer..."
                : "Ask AI"}
            </button>
          </div>
        </form>
      </section>

      {queryMutation.isPending && (
        <div className="feedback" role="status">
          <LoaderCircle
            size={18}
            className="spinner"
          />
          Retrieving knowledge and generating your answer...
        </div>
      )}

      {queryMutation.isError && (
        <p className="error-message" role="alert">
          {queryMutation.error.message}
        </p>
      )}

      {response && (
        <>
          <section className="answer-panel">
            <div className="answer-heading">
              <BrainCircuit size={24} />

              <div>
                <h2>AI Answer</h2>
                <span className="document-meta">
                  {response.model}
                </span>
              </div>
            </div>

            <p className="answered-question">
              {response.query}
            </p>

            <div
              className="answer-content"
              role="status"
            >
              {response.answer
                .split(/(\[S\d+\])/g)
                .map((part, index) => {
                  const citationId = part.match(
                    /^\[(S\d+)\]$/,
                  )?.[1];

                  if (
                    citationId &&
                    response.sources.some(
                      (source) =>
                        source.citation_id === citationId,
                    )
                  ) {
                    return (
                      <button
                        key={index}
                        className="citation-button"
                        onClick={() =>
                          focusCitation(citationId)
                        }
                        title="View cited source"
                      >
                        {part}
                      </button>
                    );
                  }

                  return <span key={index}>{part}</span>;
                })}
            </div>

            {response.status === "insufficient_context" && (
              <p className="context-notice">
                Try adding more relevant knowledge to the inbox.
              </p>
            )}
          </section>

          {response.sources.length > 0 && (
            <section className="results-section">
              <h2 className="section-title">
                Sources ({response.sources.length})
              </h2>

              <div className="knowledge-list">
                {response.sources.map((source) => (
                  <SourceCard
                    key={source.citation_id}
                    source={source}
                    citationId={source.citation_id}
                  />
                ))}
              </div>
            </section>
          )}
        </>
      )}
    </div>
  );
}
