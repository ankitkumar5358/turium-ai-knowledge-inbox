
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

from app.config import settings


def get_connection() -> sqlite3.Connection:
    """Create and configure a SQLite connection."""

    settings.database_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    connection = sqlite3.connect(
        str(settings.database_path),
        timeout=10,
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 5000")

    return connection


@contextmanager
def get_db() -> Iterator[sqlite3.Connection]:
    """Manage transactions and database connection lifecycle."""

    connection = get_connection()

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def migrate_db(connection: sqlite3.Connection) -> None:
    """Add missing columns to existing local databases."""

    knowledge_columns = {
        row["name"]
        for row in connection.execute(
            "PRAGMA table_info(knowledge_items)"
        ).fetchall()
    }

    if "status" not in knowledge_columns:
        connection.execute(
            """
            ALTER TABLE knowledge_items
            ADD COLUMN status TEXT NOT NULL
            DEFAULT 'ready'
            CHECK (
                status IN (
                    'pending',
                    'processing',
                    'ready',
                    'failed'
                )
            )
            """
        )

    if "error_message" not in knowledge_columns:
        connection.execute(
            """
            ALTER TABLE knowledge_items
            ADD COLUMN error_message TEXT
            """
        )

    chunk_columns = {
        row["name"]
        for row in connection.execute(
            "PRAGMA table_info(chunks)"
        ).fetchall()
    }

    if "model_name" not in chunk_columns:
        connection.execute(
            """
            ALTER TABLE chunks
            ADD COLUMN model_name TEXT NOT NULL
            DEFAULT 'all-minilm'
            """
        )


def init_db() -> None:
    """Initialize and migrate the SQLite database."""

    with get_db() as connection:
        connection.execute("PRAGMA journal_mode = WAL")

        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS knowledge_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                source_type TEXT NOT NULL
                    CHECK (source_type IN ('text', 'url')),
                source_url TEXT,
                content TEXT NOT NULL,

                status TEXT NOT NULL DEFAULT 'ready'
                    CHECK (
                        status IN (
                            'pending',
                            'processing',
                            'ready',
                            'failed'
                        )
                    ),

                error_message TEXT,

                created_at TEXT NOT NULL DEFAULT (
                    strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                )
            );

            CREATE TABLE IF NOT EXISTS chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                knowledge_item_id INTEGER NOT NULL,
                chunk_index INTEGER NOT NULL
                    CHECK (chunk_index >= 0),
                content TEXT NOT NULL,
                embedding BLOB NOT NULL,
                model_name TEXT NOT NULL
                    DEFAULT 'all-minilm',

                created_at TEXT NOT NULL DEFAULT (
                    strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                ),

                FOREIGN KEY (knowledge_item_id)
                    REFERENCES knowledge_items(id)
                    ON DELETE CASCADE,

                UNIQUE (knowledge_item_id, chunk_index)
            );

            CREATE INDEX IF NOT EXISTS
                idx_knowledge_items_created_at
                ON knowledge_items(created_at DESC);
            """
        )

        migrate_db(connection)

        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS
                idx_knowledge_items_status
                ON knowledge_items(status)
            """
        )

        recover_interrupted_items(connection)


def recover_interrupted_items(
    connection: sqlite3.Connection,
) -> None:
    """Mark incomplete work as failed after server restart."""

    connection.execute(
        """
        UPDATE knowledge_items
        SET
            status = 'failed',
            error_message = ?
        WHERE status IN ('pending', 'processing')
        """,
        (
            "Processing was interrupted. "
            "Please add the knowledge item again.",
        ),
    )


def check_db_connection() -> bool:
    """Check database connectivity and required tables."""

    try:
        with get_db() as connection:
            connection.execute(
                "SELECT 1 FROM knowledge_items LIMIT 1"
            ).fetchone()

            connection.execute(
                "SELECT 1 FROM chunks LIMIT 1"
            ).fetchone()

        return True

    except sqlite3.Error:
        return False
