import numpy as np

from app.services.embeddings import EMBEDDING_DIM, embed_text


def _cosine(a, b) -> float:
    a, b = np.array(a), np.array(b)
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


def test_embed_text_returns_correct_dimension():
    vector = embed_text("What is the audit retention policy?")
    assert len(vector) == EMBEDDING_DIM


def test_similar_sentences_score_higher_than_unrelated():
    query = embed_text("How long are audit records kept?")
    related = embed_text("Audit records are retained for a minimum of 7 years.")
    unrelated = embed_text("The weather today is sunny with a light breeze.")

    assert _cosine(query, related) > _cosine(query, unrelated)
