from app.retrieval.cache import EmbeddingCache


class FakeEmbedder:

    def __init__(self):
        self.calls = 0

    def embed(self, documents):

        for document in documents:
            self.calls += 1

            yield [
                float(len(document)),
                1.0
            ]


def test_cache_miss(tmp_path):

    cache = EmbeddingCache(tmp_path / "cache.db")
    embedder = FakeEmbedder()

    result = cache.get_vectors(
        ["hello"],
        "test-model",
        embedder
    )

    assert result == [[5.0, 1.0]]
    assert embedder.calls == 1


def test_cache_hit(tmp_path):

    cache = EmbeddingCache(tmp_path / "cache.db")
    embedder = FakeEmbedder()

    for _ in range(2):
        cache.get_vectors(
            ["hello"],
            "test-model",
            embedder
        )

    assert embedder.calls == 1


def test_modified_document(tmp_path):

    cache = EmbeddingCache(tmp_path / "cache.db")
    embedder = FakeEmbedder()

    cache.get_vectors(
        ["original code"],
        "test-model",
        embedder
    )

    cache.get_vectors(
        ["modified code"],
        "test-model",
        embedder
    )

    assert embedder.calls == 2


def test_model_change(tmp_path):

    cache = EmbeddingCache(tmp_path / "cache.db")
    embedder = FakeEmbedder()

    cache.get_vectors(
        ["hello"],
        "model-a",
        embedder
    )

    cache.get_vectors(
        ["hello"],
        "model-b",
        embedder
    )

    assert embedder.calls == 2


def test_cache_persistence(tmp_path):

    path = tmp_path / "cache.db"

    first_cache = EmbeddingCache(path)
    first_embedder = FakeEmbedder()

    first_cache.get_vectors(
        ["hello"],
        "test-model",
        first_embedder
    )

    second_cache = EmbeddingCache(path)
    second_embedder = FakeEmbedder()

    result = second_cache.get_vectors(
        ["hello"],
        "test-model",
        second_embedder
    )

    assert result == [[5.0, 1.0]]
    assert second_embedder.calls == 0


def test_duplicate_documents(tmp_path):

    cache = EmbeddingCache(tmp_path / "cache.db")
    embedder = FakeEmbedder()

    result = cache.get_vectors(
        ["hello", "hello"],
        "test-model",
        embedder
    )

    assert len(result) == 2
    assert result[0] == result[1]
    assert embedder.calls == 1


def test_cache_statistics(tmp_path):

    cache = EmbeddingCache(tmp_path / "cache.db")
    embedder = FakeEmbedder()

    cache.get_vectors(
        ["hello", "world"],
        "test-model",
        embedder
    )

    stats = cache.stats()

    assert stats["cached_embeddings"] == 2
    assert stats["database_size_bytes"] > 0
