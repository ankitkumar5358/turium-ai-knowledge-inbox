
import { useState } from "react";
import type { FormEvent } from "react";

import { useMutation } from "@tanstack/react-query";
import { LoaderCircle, Search } from "lucide-react";

import { knowledgeApi } from "../../api/knowledge";
import SourceCard from "../../components/common/SourceCard";

export default function SearchPage() {
  const [query, setQuery] = useState("");
  const [topK, setTopK] = useState(3);
  const [minScore, setMinScore] = useState("");

  const searchMutation = useMutation({
    mutationFn: knowledgeApi.search,
  });

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!query.trim()) return;

    searchMutation.mutate({
      query: query.trim(),
      top_k: topK,
      min_score:
        minScore === "" ? null : Number(minScore),
    });
  }

  return (
    <div className="search-page">
      <div className="page-heading">
        <div>
          <h1>Semantic Search</h1>
          <p>Find relevant knowledge by meaning, not just keywords.</p>
        </div>
      </div>

      <section className="query-panel">
        <form onSubmit={handleSubmit}>
          <label htmlFor="search-query">
            Search query
          </label>

          <div className="search-input-row">
            <input
              id="search-query"
              value={query}
              onChange={(event) =>
                setQuery(event.target.value)
              }
              placeholder="How can I build REST APIs using Python?"
              maxLength={500}
              required
            />

            <button
              type="submit"
              className="primary-button"
              disabled={
                !query.trim() || searchMutation.isPending
              }
            >
              {searchMutation.isPending ? (
                <LoaderCircle
                  size={18}
                  className="spinner"
                />
              ) : (
                <Search size={18} />
              )}

              {searchMutation.isPending
                ? "Searching..."
                : "Search"}
            </button>
          </div>

          <div className="search-settings">
            <div>
              <label htmlFor="search-limit">
                Maximum results
              </label>

              <select
                id="search-limit"
                value={topK}
                onChange={(event) =>
                  setTopK(Number(event.target.value))
                }
              >
                <option value={1}>1 result</option>
                <option value={3}>3 results</option>
                <option value={5}>5 results</option>
                <option value={10}>10 results</option>
                <option value={20}>20 results</option>
              </select>
            </div>

            <div>
              <label htmlFor="search-score">
                Minimum similarity
              </label>

              <select
                id="search-score"
                value={minScore}
                onChange={(event) =>
                  setMinScore(event.target.value)
                }
              >
                <option value="">Any similarity</option>
                <option value="0.35">0.35</option>
                <option value="0.5">0.50</option>
                <option value="0.7">0.70</option>
              </select>
            </div>
          </div>
        </form>
      </section>

      {searchMutation.isError && (
        <p className="error-message" role="alert">
          {searchMutation.error.message}
        </p>
      )}

      {searchMutation.isPending && (
        <p className="feedback" role="status">
          Retrieving relevant knowledge...
        </p>
      )}

      {searchMutation.data && (
        <section className="results-section">
          <div className="list-heading">
            {searchMutation.data.count} results for "
            {searchMutation.data.query}"
          </div>

          {searchMutation.data.count === 0 ? (
            <div className="empty-state">
              <Search size={36} />
              <h2>No matching knowledge</h2>
              <p>Try another query or a lower similarity threshold.</p>
            </div>
          ) : (
            <div className="knowledge-list">
              {searchMutation.data.results.map((source) => (
                <SourceCard
                  key={source.chunk_id}
                  source={source}
                />
              ))}
            </div>
          )}
        </section>
      )}
    </div>
  );
}
