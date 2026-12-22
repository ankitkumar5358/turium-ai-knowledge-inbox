
export type SourceType = "text" | "url";

export type KnowledgeStatus =
  | "pending"
  | "processing"
  | "ready"
  | "failed";

export interface KnowledgeItem {
  id: number;
  title: string;
  source_type: SourceType;
  source_url: string | null;
  content: string;
  created_at: string;
  chunk_count: number;
  status: KnowledgeStatus;
  error_message: string | null;
}


export type KnowledgeCreate =
  | {
      title?: string;
      source_type: "text";
      content: string;
    }
  | {
      title?: string;
      source_type: "url";
      source_url: string;
    };

export interface KnowledgeListResponse {
  items: KnowledgeItem[];
  total: number;
  limit: number;
  offset: number;
  ready_count: number;
  active_count: number;
}

export interface KnowledgeDeleteResponse {
  id: number;
  message: string;
}

export interface SearchRequest {
  query: string;
  top_k?: number;
  min_score?: number | null;
}

export interface SearchResult {
  chunk_id: number;
  knowledge_item_id: number;
  title: string;
  source_type: SourceType;
  source_url: string | null;
  chunk_index: number;
  content: string;
  score: number;
}

export interface SearchResponse {
  query: string;
  results: SearchResult[];
  count: number;
}

export interface QueryRequest {
  query: string;
  top_k?: number;
  min_score?: number;
}

export interface SourceCitation extends SearchResult {
  citation_id: string;
}

export interface QueryResponse {
  query: string;
  answer: string;
  sources: SourceCitation[];
  status: "answered" | "insufficient_context";
  model: string;
}

export interface ReadinessResponse {
  status: "ready" | "not_ready";
  database: "connected" | "disconnected";
  ollama: "ready" | "missing_models" | "unavailable";
  required_models: string[];
  missing_models: string[] | null;
}
