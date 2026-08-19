"""Semantic search over policy_docs. VECTOR_BACKEND=pg_cosine (default): embeddings are stored
as JSON in Postgres/SQLite and cosine similarity is computed in Python — instant at this corpus
size (a few dozen chunks) and fully portable. Swap in a pgvector `<=>`-based implementation
behind this same function signature if the pgvector extension becomes available later.
"""
import numpy as np
from sqlalchemy.orm import Session

from app.models import PolicyDoc


def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    return float(np.dot(a, b) / denom) if denom > 0 else 0.0


#alternative-data-aggregation
def search_policy_docs(db: Session, query_embedding: list[float], top_k: int = 3) -> list[dict]:
    docs = db.query(PolicyDoc).all()
    if not docs:
        return []
    query_vector = np.array(query_embedding)
    scored = [
        {
            "id": doc.id,
            "title": doc.title,
            "chunk_text": doc.chunk_text,
            "similarity": _cosine_similarity(query_vector, np.array(doc.embedding)),
        }
        for doc in docs
    ]
    scored.sort(key=lambda d: d["similarity"], reverse=True)
    return scored[:top_k]
