
from typing import Any

from app.database import get_db
from app.config import settings

class KnowledgeRepository:
    """Handle knowledge item and chunk persistence."""

    SELECT_ITEM = """
        SELECT
            k.*,
            (
                SELECT COUNT(*)
                FROM chunks c
                WHERE c.knowledge_item_id = k.id
            ) AS chunk_count
        FROM knowledge_items k
    """

    def create(
        self,
        *,
        title: str,
        source_type: str,
        source_url: str | None,
        content: str,
        chunks: list[str],
        embeddings: list[bytes],
    ) -> dict[str, Any]:
        """Store a knowledge item and its chunks atomically."""

        if not chunks:
            raise ValueError("At least one chunk is required")

        if len(chunks) != len(embeddings):
            raise ValueError(
                "Chunk and embedding counts must match"
            )

        with get_db() as connection:
            cursor = connection.execute(
                """
                INSERT INTO knowledge_items (
                    title,
                    source_type,
                    source_url,
                    content
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    title,
                    source_type,
                    source_url,
                    content,
                ),
            )

            item_id = cursor.lastrowid

            
            connection.executemany(
                """
                INSERT INTO chunks (
                    knowledge_item_id,
                    chunk_index,
                    content,
                    embedding,
                    model_name
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                [
                    (
                        item_id,
                        index,
                        chunk,
                        embedding,
                        settings.ollama_embedding_model,
                    )
                    for index, (chunk, embedding) in enumerate(
                        zip(chunks, embeddings, strict=True)
                    )
                ],
            )

            
            row = connection.execute(
                self.SELECT_ITEM + " WHERE k.id = ?",
                (item_id,),
            ).fetchone()

            if row is None:
                raise RuntimeError(
                    "Failed to retrieve created knowledge item"
                )

            return dict(row)

    def get_by_id(
        self,
        item_id: int,
    ) -> dict[str, Any] | None:
        """Retrieve one knowledge item by ID."""

        with get_db() as connection:
            row = connection.execute(
                self.SELECT_ITEM + " WHERE k.id = ?",
                (item_id,),
            ).fetchone()

            return dict(row) if row else None

    def list_items(
        self,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        """Retrieve paginated knowledge items."""

        if not 1 <= limit <= 100 or offset < 0:
            raise ValueError("Invalid pagination parameters")

        with get_db() as connection:
            rows = connection.execute(
                self.SELECT_ITEM
                + """
                ORDER BY k.created_at DESC, k.id DESC
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            ).fetchall()

            total = connection.execute(
                "SELECT COUNT(*) FROM knowledge_items"
            ).fetchone()[0]

            return [dict(row) for row in rows], total

    def delete(self, item_id: int) -> bool:
        """Delete an item and its associated chunks."""

        with get_db() as connection:
            cursor = connection.execute(
                "DELETE FROM knowledge_items WHERE id = ?",
                (item_id,),
            )

            return cursor.rowcount > 0

    def get_chunks(
        self,
        item_id: int,
    ) -> list[dict[str, Any]]:
        """Retrieve all chunks belonging to a knowledge item."""

        with get_db() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM chunks
                WHERE knowledge_item_id = ?
                ORDER BY chunk_index ASC
                """,
                (item_id,),
            ).fetchall()

            return [dict(row) for row in rows]


    
    def get_all_chunks(self) -> list[dict[str, Any]]:
        """Retrieve ready chunks for the configured embedding model."""

        with get_db() as connection:
            rows = connection.execute(
                """
                SELECT
                    c.id AS chunk_id,
                    c.knowledge_item_id,
                    c.chunk_index,
                    c.content,
                    c.embedding,
                    c.model_name,
                    k.title,
                    k.source_type,
                    k.source_url
                FROM chunks c
                INNER JOIN knowledge_items k
                    ON c.knowledge_item_id = k.id
                WHERE k.status = 'ready'
                    AND c.model_name = ?
                ORDER BY c.id ASC
                """,
                (settings.ollama_embedding_model,),
            ).fetchall()

            return [dict(row) for row in rows]

        

    def create_pending(
        self,
        *,
        title: str,
        source_type: str,
        source_url: str | None,
        content: str,
    ) -> dict[str, Any]:
        """Create a pending item before background processing."""

        with get_db() as connection:
            cursor = connection.execute(
                """
                INSERT INTO knowledge_items (
                    title,
                    source_type,
                    source_url,
                    content,
                    status
                )
                VALUES (?, ?, ?, ?, 'pending')
                """,
                (
                    title,
                    source_type,
                    source_url,
                    content,
                ),
            )

            row = connection.execute(
                self.SELECT_ITEM + " WHERE k.id = ?",
                (cursor.lastrowid,),
            ).fetchone()

            if row is None:
                raise RuntimeError(
                    "Unable to retrieve pending item"
                )

            return dict(row)

    def mark_processing(self, item_id: int) -> bool:
        """Claim a pending knowledge item for processing."""

        with get_db() as connection:
            cursor = connection.execute(
                """
                UPDATE knowledge_items
                SET
                    status = 'processing',
                    error_message = NULL
                WHERE id = ?
                    AND status = 'pending'
                """,
                (item_id,),
            )

            return cursor.rowcount > 0

    def complete_processing(
        self,
        *,
        item_id: int,
        title: str,
        source_url: str | None,
        content: str,
        chunks: list[str],
        embeddings: list[bytes],
    ) -> bool:
        """Atomically store processed content and mark ready."""

        if not chunks or len(chunks) != len(embeddings):
            raise ValueError(
                "Invalid chunk or embedding count"
            )

        with get_db() as connection:
            cursor = connection.execute(
                """
                UPDATE knowledge_items
                SET
                    title = ?,
                    source_url = ?,
                    content = ?,
                    status = 'ready',
                    error_message = NULL
                WHERE id = ?
                    AND status = 'processing'
                """,
                (
                    title,
                    source_url,
                    content,
                    item_id,
                ),
            )

            if cursor.rowcount == 0:
                return False

            connection.executemany(
                """
                INSERT INTO chunks (
                    knowledge_item_id,
                    chunk_index,
                    content,
                    embedding,
                    model_name
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                [
                    (
                        item_id,
                        index,
                        chunk,
                        embedding,
                        settings.ollama_embedding_model,
                    )
                    for index, (chunk, embedding) in enumerate(
                        zip(chunks, embeddings, strict=True)
                    )
                ],
            )

            return True

    def mark_failed(
        self,
        item_id: int,
        error_message: str,
    ) -> bool:
        """Record a failed background ingestion."""

        with get_db() as connection:
            cursor = connection.execute(
                """
                UPDATE knowledge_items
                SET
                    status = 'failed',
                    error_message = ?
                WHERE id = ?
                    AND status IN ('pending', 'processing')
                """,
                (
                    error_message[:500],
                    item_id,
                ),
            )

            return cursor.rowcount > 0



    def get_processing_counts(self) -> tuple[int, int]:
        """Return searchable and actively processing item counts."""

        with get_db() as connection:
            row = connection.execute(
                """
                SELECT
                    COUNT(
                        CASE
                            WHEN k.status = 'ready'
                            AND EXISTS (
                                SELECT 1
                                FROM chunks c
                                WHERE c.knowledge_item_id = k.id
                                    AND c.model_name = ?
                            )
                            THEN 1
                        END
                    ) AS ready_count,

                    COUNT(
                        CASE
                            WHEN k.status IN (
                                'pending',
                                'processing'
                            )
                            THEN 1
                        END
                    ) AS active_count

                FROM knowledge_items k
                """,
                (settings.ollama_embedding_model,),
            ).fetchone()

            return row["ready_count"], row["active_count"]



knowledge_repository = KnowledgeRepository()
