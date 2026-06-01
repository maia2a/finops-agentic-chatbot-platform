import hashlib
import math
from typing import Any

import chromadb
from chromadb.config import Settings as ChromaSettings
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.config import get_settings
from src.domain.finops import models
from src.shared.logging import get_logger

logger = get_logger(__name__)

_DIM = 384


def _hash_embed(text: str) -> list[float]:
    """Deterministic lightweight embedding for demo/CI without heavy models."""
    digest = hashlib.sha256(text.encode()).digest()
    vec = [((digest[i % len(digest)] / 255.0) * 2 - 1) for i in range(_DIM)]
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


class EmbeddingService:
    def __init__(self):
        self._model = None
        settings = get_settings()
        if settings.environment == "test":
            return
        try:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(settings.embedding_model)
        except Exception as exc:
            logger.warning("embedding_model_fallback", error=str(exc))

    def embed(self, texts: list[str]) -> list[list[float]]:
        if self._model:
            return self._model.encode(texts, show_progress_bar=False).tolist()
        return [_hash_embed(t) for t in texts]


class VectorStore:
    def __init__(self, persist_dir: str | None = None):
        settings = get_settings()
        path = persist_dir or settings.chroma_persist_dir
        self.client = chromadb.PersistentClient(
            path=path,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(
            name="finops_policies",
            metadata={"hnsw:space": "cosine"},
        )
        self.embedder = EmbeddingService()

    def upsert_chunks(self, ids: list[str], documents: list[str], metadatas: list[dict[str, Any]]) -> None:
        embeddings = self.embedder.embed(documents)
        self.collection.upsert(ids=ids, documents=documents, metadatas=metadatas, embeddings=embeddings)

    def query(
        self,
        query_text: str,
        top_k: int = 4,
        where: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        embedding = self.embedder.embed([query_text])[0]
        result = self.collection.query(
            query_embeddings=[embedding],
            n_results=top_k,
            where=where,
        )
        docs = result.get("documents", [[]])[0]
        metas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]
        ids = result.get("ids", [[]])[0]
        return [
            {
                "id": ids[i],
                "content": docs[i],
                "metadata": metas[i] or {},
                "score": 1 - (distances[i] if distances else 0),
            }
            for i in range(len(docs))
        ]

    def count(self) -> int:
        return self.collection.count()


def sync_db_chunks_to_vector_store(db: Session, store: VectorStore | None = None) -> int:
    store = store or VectorStore()
    chunks = db.scalars(select(models.RagChunk)).all()
    if not chunks:
        return 0
    ids = [f"{c.doc_id}_{c.chunk_index}" for c in chunks]
    documents = [c.content for c in chunks]
    metadatas = [c.chunk_metadata or {} for c in chunks]
    store.upsert_chunks(ids, documents, metadatas)
    return len(chunks)
