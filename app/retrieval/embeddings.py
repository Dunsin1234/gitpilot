from functools import lru_cache

from fastembed import TextEmbedding


MODEL_NAME = "BAAI/bge-small-en-v1.5"


@lru_cache(maxsize=1)
def get_embedder():
    print(
        "[Embeddings] Loading embedding model...",
        flush=True
    )

    return TextEmbedding(model_name=MODEL_NAME)


if __name__ == "__main__":
    model = get_embedder()

    documents = [
        "Validate user authentication tokens",
        "Calculate shopping cart total",
        "Refresh expired authentication sessions"
    ]

    vectors = list(model.embed(documents))

    print("Documents:", len(vectors))
    print("Vector dimensions:", len(vectors[0]))
    print("Sample values:", vectors[0][:5])
