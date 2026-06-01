from src.domain.finops.repository import FinOpsRepository


class FinOpsService:
    def __init__(self, repository: FinOpsRepository):
        self.repository = repository
