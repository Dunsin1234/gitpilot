import os
import json
import hashlib
import sqlite3

from pathlib import Path
from contextlib import closing


class EmbeddingCache:

    def __init__(self, db_path=None):

        self.db_path = Path(
            db_path or os.getenv(
                "EMBEDDING_CACHE_PATH",
                ".cache/embeddings.db"
            )
        )

        self.db_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with closing(self.connect()) as conn:
            with conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS embeddings (
                        cache_key TEXT PRIMARY KEY,
                        model TEXT NOT NULL,
                        vector TEXT NOT NULL,
                        created_at DATETIME
                            DEFAULT CURRENT_TIMESTAMP
                    )
                """)

    def connect(self):
        return sqlite3.connect(
            str(self.db_path),
            timeout=30
        )

    @staticmethod
    def generate_key(model, document):
        payload = json.dumps(
            [model, document],
            ensure_ascii=False
        )

        return hashlib.sha256(
            payload.encode("utf-8")
        ).hexdigest()

    def get_vectors(self, documents, model, embedder):

        keys = [
            self.generate_key(model, document)
            for document in documents
        ]

        unique_documents = dict(zip(keys, documents))

        cached = {}
        missing = {}

        with closing(self.connect()) as conn:

            for key, document in unique_documents.items():

                row = conn.execute(
                    """
                    SELECT vector
                    FROM embeddings
                    WHERE cache_key = ?
                    """,
                    (key,)
                ).fetchone()

                if row:
                    cached[key] = json.loads(row[0])
                else:
                    missing[key] = document

        hits = sum(key in cached for key in keys)

        print(
            f"[Cache] Hits: {hits} | "
            f"Misses: {len(keys) - hits}",
            flush=True
        )

        if missing:

            vectors = [
                list(map(float, vector))
                for vector in embedder.embed(
                    list(missing.values())
                )
            ]

            if len(vectors) != len(missing):
                raise RuntimeError(
                    "Unexpected embedding count"
                )

            records = []

            for key, vector in zip(missing, vectors):

                cached[key] = vector

                records.append((
                    key,
                    model,
                    json.dumps(vector)
                ))

            with closing(self.connect()) as conn:
                with conn:
                    conn.executemany(
                        """
                        INSERT OR IGNORE INTO embeddings
                        (cache_key, model, vector)
                        VALUES (?, ?, ?)
                        """,
                        records
                    )

        return [cached[key] for key in keys]

    def stats(self):

        with closing(self.connect()) as conn:

            count = conn.execute(
                "SELECT COUNT(*) FROM embeddings"
            ).fetchone()[0]

        return {
            "cached_embeddings": count,
            "database_size_bytes":
                self.db_path.stat().st_size
        }


if __name__ == "__main__":

    cache = EmbeddingCache()

    print(cache.stats())
