from src.domain.rag.retriever import FinOpsRetriever


def test_rag_returns_relevant_document(db_session):
    retriever = FinOpsRetriever(db_session)
    sources, insufficient = retriever.retrieve(
        "untagged resources mandatory tags",
        provider="aws",
        policy_type="tagging",
    )
    assert insufficient is False
    assert len(sources) >= 1
    doc_ids = [s.get("metadata", {}).get("doc_id", "") for s in sources]
    assert any("cloud_tagging" in d for d in doc_ids)


def test_rag_fallback_when_no_results(db_session, monkeypatch):
    retriever = FinOpsRetriever(db_session)

    def empty_query(*args, **kwargs):
        return []

    monkeypatch.setattr(retriever.vector_store, "query", empty_query)
    sources, insufficient = retriever.retrieve("xyz unknown policy qwerty")
    assert insufficient is True
    assert sources == []
