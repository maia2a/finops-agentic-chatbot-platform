from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.database.session import get_db
from src.domain.finops.repository import FinOpsRepository
from src.domain.finops.schemas import OptimizationRecommendationOut

router = APIRouter(tags=["recommendations"])


@router.get("/recommendations", response_model=list[OptimizationRecommendationOut])
def list_recommendations(db: Session = Depends(get_db)):
    repo = FinOpsRepository(db)
    return repo.list_recommendations()
