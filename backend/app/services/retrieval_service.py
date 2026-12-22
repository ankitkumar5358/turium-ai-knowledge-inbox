
import numpy as np

from app.repositories.knowledge_repository import (
    knowledge_repository,
)
from app.schemas.search import (
    SearchRequest,
    SearchResponse,
    SearchResult,
)
from app.services.embedding_service import (
    embedding_service,
)


class RetrievalService:
    """Perform semantic retrieval using cosine similarity."""

    def search(
        self,
        payload: SearchRequest,
    ) -> SearchResponse:
        """Return knowledge chunks ranked by semantic relevance."""

        stored_chunks = knowledge_repository.get_all_chunks()

        if not stored_chunks:
            return SearchResponse(
                query=payload.query,
                results=[],
                count=0,
            )

        query_vector = embedding_service.embed_text(
            payload.query
        )

        stored_vectors = np.stack(
            [
                embedding_service.deserialize(
                    chunk["embedding"]
                )
                for chunk in stored_chunks
            ]
        )

        query_norm = np.linalg.norm(query_vector)

        stored_norms = np.linalg.norm(
            stored_vectors,
            axis=1,
        )

        scores = (
            stored_vectors @ query_vector
        ) / (
            stored_norms * query_norm
        )

        scores = np.clip(scores, -1.0, 1.0)

        ranked_indices = np.argsort(
            -scores,
            kind="stable",
        )

        results: list[SearchResult] = []

        for index in ranked_indices:
            score = float(scores[index])

            if (
                payload.min_score is not None
                and score < payload.min_score
            ):
                continue

            chunk = stored_chunks[index]

            results.append(
                SearchResult(
                    chunk_id=chunk["chunk_id"],
                    knowledge_item_id=chunk[
                        "knowledge_item_id"
                    ],
                    title=chunk["title"],
                    source_type=chunk["source_type"],
                    source_url=chunk["source_url"],
                    chunk_index=chunk["chunk_index"],
                    content=chunk["content"],
                    score=round(score, 6),
                )
            )

            if len(results) >= payload.top_k:
                break

        return SearchResponse(
            query=payload.query,
            results=results,
            count=len(results),
        )


retrieval_service = RetrievalService()
