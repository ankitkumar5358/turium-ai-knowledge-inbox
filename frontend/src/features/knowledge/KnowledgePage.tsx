
import { useState } from "react";

import {
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import {
  ChevronLeft,
  ChevronRight,
  ExternalLink,
  FileText,
  Globe,
  Inbox,
  Plus,
  Trash2,
} from "lucide-react";

import { knowledgeApi } from "../../api/knowledge";
import type { KnowledgeItem } from "../../types/api";

import KnowledgeForm from "./KnowledgeForm";

const PAGE_SIZE = 10;

function formatDate(value: string) {
  return new Intl.DateTimeFormat("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

export default function KnowledgePage() {
  const queryClient = useQueryClient();

  const [showForm, setShowForm] = useState(false);
  const [offset, setOffset] = useState(0);


  const knowledge = useQuery({
    queryKey: ["knowledge", PAGE_SIZE, offset],

    queryFn: ({ signal }) =>
      knowledgeApi.list(PAGE_SIZE, offset, signal),

    refetchInterval: (query) => {
      const activeCount =
        query.state.data?.active_count ?? 0;

      return activeCount > 0 ? 2000 : false;
    },
  });


  const deleteMutation = useMutation({
    mutationFn: knowledgeApi.remove,

    onSuccess: async () => {
      if (
        knowledge.data?.items.length === 1 &&
        offset > 0
      ) {
        setOffset((value) =>
          Math.max(0, value - PAGE_SIZE),
        );
      }

      await queryClient.invalidateQueries({
        queryKey: ["knowledge"],
      });
    },
  });

  function handleDelete(item: KnowledgeItem) {
    const confirmed = window.confirm(
      `Delete "${item.title}"? This cannot be undone.`,
    );

    if (confirmed) {
      deleteMutation.mutate(item.id);
    }
  }

  const total = knowledge.data?.total ?? 0;

  return (
    <div className="knowledge-page">
      <div className="page-heading">
        <div>
          <h1>Knowledge Inbox</h1>
          <p>Manage the documents used by your AI assistant.</p>
        </div>

        <button
          className="primary-button"
          onClick={() => setShowForm(true)}
          disabled={showForm}
        >
          <Plus size={18} />
          Add knowledge
        </button>
      </div>

      {showForm && (
        <KnowledgeForm
          onClose={() => setShowForm(false)}
          onCreated={() => setOffset(0)}
        />
      )}

      {knowledge.isPending && (
        <p className="feedback">Loading knowledge...</p>
      )}

      {knowledge.isError && (
        <p className="error-message" role="alert">
          {knowledge.error.message}
        </p>
      )}

      {deleteMutation.isError && (
        <p className="error-message" role="alert">
          {deleteMutation.error.message}
        </p>
      )}

      {knowledge.data && (
        <>   
            <div className="list-heading inbox-summary">
              <span>
                {total} {total === 1 ? "item" : "items"}
              </span>

              <span className="ready-count">
                {knowledge.data.ready_count} ready
              </span>

              {knowledge.data.active_count > 0 && (
                <span
                  className="active-count"
                  role="status"
                >
                  {knowledge.data.active_count} processing
                </span>
              )}
            </div>


          {total === 0 ? (
            <div className="empty-state">
              <Inbox size={40} />
              <h2>No knowledge added yet</h2>
              <p>Add text or a website to get started.</p>

              <button
                className="primary-button"
                onClick={() => setShowForm(true)}
              >
                <Plus size={18} />
                Add knowledge
              </button>
            </div>
          ) : (
            <div className="knowledge-list">
              {knowledge.data.items.map((item) => (
                <article
                  className="knowledge-card"
                  key={item.id}
                >
                  <div className="knowledge-card-main">
                    <div className="document-icon">
                      {item.source_type === "url" ? (
                        <Globe size={22} />
                      ) : (
                        <FileText size={22} />
                      )}
                    </div>

                    <div className="document-info">            
                    <div className="document-title-row">
                      <h3>{item.title}</h3>
                      <span
                        className={`status-badge status-${item.status}`}
                        role="status"
                      >
                        <span className="badge-indicator" />
                        {item.status.charAt(0).toUpperCase() +
                          item.status.slice(1)}
                      </span>
                    </div>

                      <div className="document-meta">
                        <span>
                          {item.source_type === "url"
                            ? "Website"
                            : "Text"}
                        </span>

                       <span>
                        {item.status === "ready"
                          ? `${item.chunk_count} ${
                              item.chunk_count === 1 ? "chunk" : "chunks"
                            }`
                          : item.status === "failed"
                            ? "Not indexed"
                            : "Awaiting embeddings"}
                      </span>

                        <span>
                          {formatDate(item.created_at)}
                        </span>
                      </div>

                      {item.source_url && (
                        <a
                          className="source-link"
                          href={item.source_url}
                          target="_blank"
                          rel="noopener noreferrer"
                        >
                          View website
                          <ExternalLink size={13} />
                        </a>
                      )}
                    </div>

                    <button
                      className="icon-button delete-button"
                      aria-label={`Delete ${item.title}`}
                      title="Delete"
                      onClick={() => handleDelete(item)}
                      disabled={deleteMutation.isPending}
                    >
                      <Trash2 size={19} />
                    </button>
                  </div>

                    {item.status === "failed" && (
                      <div
                        className="processing-error"
                        role="alert"
                      >
                        {item.error_message ||
                          "Knowledge processing failed."}
                      </div>
                    )}

                  <details className="document-content">
                    <summary>View content</summary>
                    <p>{item.content}</p>
                  </details>
                </article>
              ))}
            </div>
          )}

          {total > PAGE_SIZE && (
            <div className="pagination">
              <button
                className="secondary-button"
                onClick={() =>
                  setOffset((value) =>
                    Math.max(0, value - PAGE_SIZE),
                  )
                }
                disabled={offset === 0}
              >
                <ChevronLeft size={17} />
                Previous
              </button>

              <span>
                {offset + 1}–
                {Math.min(offset + PAGE_SIZE, total)}
                {" of "}
                {total}
              </span>

              <button
                className="secondary-button"
                onClick={() =>
                  setOffset((value) => value + PAGE_SIZE)
                }
                disabled={offset + PAGE_SIZE >= total}
              >
                Next
                <ChevronRight size={17} />
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
