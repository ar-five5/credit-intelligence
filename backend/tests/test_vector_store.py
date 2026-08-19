from app.models import PolicyDoc
from app.services.vector_store import search_policy_docs


def _add_doc(db_session, title, embedding):
    doc = PolicyDoc(title=title, chunk_text=f"Content for {title}", embedding=embedding)
    db_session.add(doc)
    db_session.commit()
    return doc


def test_search_ranks_by_cosine_similarity(db_session):
    _add_doc(db_session, "Exact Match", [1.0, 0.0, 0.0])
    _add_doc(db_session, "Orthogonal", [0.0, 1.0, 0.0])
    _add_doc(db_session, "Close Match", [0.9, 0.1, 0.0])

    results = search_policy_docs(db_session, [1.0, 0.0, 0.0], top_k=3)
    titles = [r["title"] for r in results]
    assert titles == ["Exact Match", "Close Match", "Orthogonal"]
    assert abs(results[0]["similarity"] - 1.0) < 1e-9


def test_search_respects_top_k(db_session):
    for i in range(5):
        _add_doc(db_session, f"Doc {i}", [float(i), 1.0, 0.0])
    results = search_policy_docs(db_session, [1.0, 1.0, 0.0], top_k=2)
    assert len(results) == 2


def test_search_empty_corpus_returns_empty(db_session):
    assert search_policy_docs(db_session, [1.0, 0.0, 0.0]) == []
