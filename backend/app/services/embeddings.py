"""fastembed wrapper — local ONNX embedding model, no API key needed. Model weights download
once (~130MB) and are cached under the local fastembed/huggingface cache directory.
"""
from functools import lru_cache

from fastembed import TextEmbedding

MODEL_NAME = "BAAI/bge-small-en-v1.5"
EMBEDDING_DIM = 384


@lru_cache(maxsize=1)
def _get_model() -> TextEmbedding:
    return TextEmbedding(model_name=MODEL_NAME)


#alternative-data-aggregation
def embed_texts(texts: list[str]) -> list[list[float]]:
    model = _get_model()
    return [vector.tolist() for vector in model.embed(texts)]


def embed_text(text: str) -> list[float]:
    return embed_texts([text])[0]
