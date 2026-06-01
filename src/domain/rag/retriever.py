from typing import Any

from sqlalchemy.orm import Session

from src.config import get_settings
from src.domain.rag.vector_store import VectorStore, sync_db_chunks_to_vector_store
from src.shared.logging import get_logger

logger = get_logger(__name__)

RELEVANCE_THRESHOLD = 0.25


class FinOpsRetriever:
    def __init__(self, db: Session, vector_store: VectorStore | None = None):
        self.db = db
        self.settings = get_settings()
        self.vector_store = vector_store or VectorStore()

    def ensure_index(self) -> None:
        if self.vector_store.count() == 0:
            sync_db_chunks_to_vector_store(self.db, self.vector_store)

    def retrieve(
        self,
        query: str,
        provider: str | None = None,
        policy_type: str | None = None,
        top_k: int | None = None,
    ) -> tuple[list[dict[str, Any]], bool]:
        self.ensure_index()
        top_k = top_k or self.settings.rag_top_k
        where: dict[str, Any] | None = None
        filters = []
        if provider:
            filters.append({"provider": provider})
        if policy_type:
            filters.append({"policy_type": policy_type})
        if len(filters) == 1:
            where = filters[0]
        elif len(filters) > 1:
            where = {"$and": filters}

        results = self.vector_store.query(query, top_k=top_k, where=where)
        if not results and where:
            results = self.vector_store.query(query, top_k=top_k)
        if not results:
            insufficient = True
            relevant = []
        else:
            relevant = [r for r in results if r.get("score", 0) >= RELEVANCE_THRESHOLD]
            if not relevant:
                relevant = results[:1]
            insufficient = False
        logger.info(
            "rag_retrieval",
            chunk_count=len(relevant),
            insufficient=insufficient,
        )
        return relevant, insufficient
