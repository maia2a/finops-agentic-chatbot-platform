from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.database.session import get_db
from src.domain.finops.repository import FinOpsRepository
from src.domain.rag.vector_store import sync_db_chunks_to_vector_store
from src.shared.responses import APIResponse

router = APIRouter(prefix="/rag", tags=["rag"])


@router.get("/documents")
def list_rag_documents(db: Session = Depends(get_db)):
    repo = FinOpsRepository(db)
    docs = repo.list_rag_documents()
    return APIResponse(
        data=[
            {
                "doc_id": d.doc_id,
                "title": d.title,
                "policy_type": d.policy_type,
                "provider": d.provider,
                "service": d.service,
            }
            for d in docs
        ]
    )


@router.post("/reindex")
def reindex_rag(db: Session = Depends(get_db)):
    count = sync_db_chunks_to_vector_store(db)
    return APIResponse(data={"chunks_indexed": count}, message="RAG index rebuilt")
