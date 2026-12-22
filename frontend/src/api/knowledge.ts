
import { apiRequest } from "./client";

import type {
  KnowledgeCreate,
  KnowledgeItem,
  KnowledgeListResponse,
  KnowledgeDeleteResponse,
  SearchRequest,
  SearchResponse,
  QueryRequest,
  QueryResponse,
  ReadinessResponse,
} from "../types/api";

export const knowledgeApi = {
  getReadiness(signal?: AbortSignal) {
    return apiRequest<ReadinessResponse>(
      "/readiness",
      { signal },
      [503],
    );
  },

  list(
    limit = 20,
    offset = 0,
    signal?: AbortSignal,
  ) {
    const params = new URLSearchParams({
      limit: String(limit),
      offset: String(offset),
    });

    return apiRequest<KnowledgeListResponse>(
      `/knowledge?${params}`,
      { signal },
    );
  },

  getById(id: number, signal?: AbortSignal) {
    return apiRequest<KnowledgeItem>(
      `/knowledge/${id}`,
      { signal },
    );
  },

  create(payload: KnowledgeCreate) {
    return apiRequest<KnowledgeItem>("/knowledge", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  ingest(payload: KnowledgeCreate) {
    return apiRequest<KnowledgeItem>("/ingest", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  remove(id: number) {
    return apiRequest<KnowledgeDeleteResponse>(
      `/knowledge/${id}`,
      {
        method: "DELETE",
      },
    );
  },

  search(payload: SearchRequest) {
    return apiRequest<SearchResponse>("/search", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  query(payload: QueryRequest) {
    return apiRequest<QueryResponse>("/query", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
};
