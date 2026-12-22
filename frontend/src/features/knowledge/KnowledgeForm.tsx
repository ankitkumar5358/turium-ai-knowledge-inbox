
import { useState } from "react";
import type { FormEvent } from "react";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { FileText, Globe, LoaderCircle, X } from "lucide-react";

import { knowledgeApi } from "../../api/knowledge";
import type {
  KnowledgeCreate,
  SourceType,
} from "../../types/api";

interface KnowledgeFormProps {
  onClose: () => void;
  onCreated: () => void;
}

export default function KnowledgeForm({
  onClose,
  onCreated,
}: KnowledgeFormProps) {
  const queryClient = useQueryClient();

  const [sourceType, setSourceType] =
    useState<SourceType>("text");

  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [sourceUrl, setSourceUrl] = useState("");

  const createMutation = useMutation({
    mutationFn: knowledgeApi.ingest,

    onSuccess: async () => {
      onCreated();

      await queryClient.invalidateQueries({
        queryKey: ["knowledge"],
      });

      onClose();
    },
  });

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const trimmedTitle = title.trim() || undefined;

    const payload: KnowledgeCreate =
      sourceType === "text"
        ? {
            source_type: "text",
            title: trimmedTitle,
            content: content.trim(),
          }
        : {
            source_type: "url",
            title: trimmedTitle,
            source_url: sourceUrl.trim(),
          };

    createMutation.mutate(payload);
  }

  const canSubmit =
    sourceType === "text"
      ? content.trim().length > 0
      : sourceUrl.trim().length > 0;

  return (
    <section className="knowledge-form">
      <div className="form-heading">
        <h2>Add knowledge</h2>

        <button
          type="button"
          className="icon-button"
          onClick={onClose}
          disabled={createMutation.isPending}
          aria-label="Close add knowledge form"
        >
          <X size={20} />
        </button>
      </div>

      <div className="source-switch">
        <button
          type="button"
          className={sourceType === "text" ? "selected" : ""}
          onClick={() => setSourceType("text")}
          disabled={createMutation.isPending}
          aria-pressed={sourceType === "text"}
        >
          <FileText size={18} />
          Text
        </button>

        <button
          type="button"
          className={sourceType === "url" ? "selected" : ""}
          onClick={() => setSourceType("url")}
          disabled={createMutation.isPending}
          aria-pressed={sourceType === "url"}
        >
          <Globe size={18} />
          Website URL
        </button>
      </div>

      <form onSubmit={handleSubmit}>
        <label htmlFor="knowledge-title">
          Title (optional)
        </label>

        <input
          id="knowledge-title"
          value={title}
          onChange={(event) => setTitle(event.target.value)}
          placeholder="Enter a title"
          maxLength={255}
          disabled={createMutation.isPending}
        />

        {sourceType === "text" ? (
          <>
            <label htmlFor="knowledge-content">
              Content
            </label>

            <textarea
              id="knowledge-content"
              value={content}
              onChange={(event) =>
                setContent(event.target.value)
              }
              placeholder="Paste your notes, documentation or text..."
              maxLength={100000}
              rows={7}
              required
              disabled={createMutation.isPending}
            />
          </>
        ) : (
          <>
            <label htmlFor="knowledge-url">Website URL</label>

            <input
              id="knowledge-url"
              type="url"
              value={sourceUrl}
              onChange={(event) =>
                setSourceUrl(event.target.value)
              }
              placeholder="https://example.com"
              required
              disabled={createMutation.isPending}
            />
          </>
        )}

        {createMutation.isError && (
          <p className="error-message" role="alert">
            {createMutation.error.message}
          </p>
        )}

        <div className="form-actions">
          <button
            type="button"
            className="secondary-button"
            onClick={onClose}
            disabled={createMutation.isPending}
          >
            Cancel
          </button>

        
          <button
            type="submit"
            className="primary-button"
            disabled={
              !canSubmit || createMutation.isPending
            }
          >
            {createMutation.isPending && (
              <LoaderCircle
                size={17}
                className="spinner"
              />
            )}

            {createMutation.isPending
              ? "Queuing..."
              : "Add knowledge"}
          </button>

        </div>
      </form>
    </section>
  );
}
