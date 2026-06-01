from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.domain.finops import models


class FinOpsRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_monthly_spend(self, provider: str, month: date) -> float:
        stmt = select(func.coalesce(func.sum(models.CostRecord.amount_usd), 0.0)).where(
            models.CostRecord.provider == provider,
            models.CostRecord.month == month,
        )
        return float(self.db.scalar(stmt) or 0.0)

    def list_top_cost_services(self, provider: str, month: date, limit: int = 5) -> list[dict]:
        stmt = (
            select(
                models.CloudService.service_name,
                func.sum(models.CostRecord.amount_usd).label("total"),
            )
            .join(models.CloudService, models.CostRecord.service_id == models.CloudService.id)
            .where(models.CostRecord.provider == provider, models.CostRecord.month == month)
            .group_by(models.CloudService.service_name)
            .order_by(func.sum(models.CostRecord.amount_usd).desc())
            .limit(limit)
        )
        rows = self.db.execute(stmt).all()
        return [{"service_name": r[0], "amount_usd": float(r[1])} for r in rows]

    def get_previous_month_spend(self, provider: str, month: date) -> float:
        if month.month == 1:
            prev = date(month.year - 1, 12, 1)
        else:
            prev = date(month.year, month.month - 1, 1)
        return self.get_monthly_spend(provider, prev)

    def list_budgets(self, provider: str, month: date) -> list[models.Budget]:
        return list(
            self.db.scalars(
                select(models.Budget).where(
                    models.Budget.provider == provider, models.Budget.month == month
                )
            ).all()
        )

    def get_resource_owner(self, resource_id: str) -> models.ResourceOwner | None:
        return self.db.scalar(
            select(models.ResourceOwner).where(models.ResourceOwner.resource_id == resource_id)
        )

    def list_untagged_resources(self, provider: str) -> list[models.CloudResource]:
        resources = self.db.scalars(
            select(models.CloudResource).where(models.CloudResource.provider == provider)
        ).all()
        return [r for r in resources if not r.tags or len(r.tags) == 0]

    def list_idle_resources(self, provider: str) -> list[models.CloudResource]:
        return list(
            self.db.scalars(
                select(models.CloudResource).where(
                    models.CloudResource.provider == provider,
                    models.CloudResource.is_idle.is_(True),
                )
            ).all()
        )

    def team_cost_totals(self, provider: str, month: date) -> list[dict]:
        stmt = (
            select(
                models.ResourceOwner.team,
                func.sum(models.CostRecord.amount_usd).label("total"),
            )
            .join(
                models.CloudResource,
                models.ResourceOwner.resource_id == models.CloudResource.resource_id,
            )
            .join(models.CostRecord, models.CostRecord.account_id == models.CloudResource.account_id)
            .where(models.CostRecord.provider == provider, models.CostRecord.month == month)
            .group_by(models.ResourceOwner.team)
            .order_by(func.sum(models.CostRecord.amount_usd).desc())
        )
        rows = self.db.execute(stmt).all()
        return [{"team": r[0], "amount_usd": float(r[1])} for r in rows]

    def create_recommendation(
        self,
        *,
        session_id: str | None,
        agent_run_id: str | None,
        provider: str,
        recommendation_type: str,
        title: str,
        description: str,
        estimated_savings_usd: float,
        ticket_id: str | None = None,
    ) -> models.OptimizationRecommendation:
        rec = models.OptimizationRecommendation(
            session_id=session_id,
            agent_run_id=agent_run_id,
            provider=provider,
            recommendation_type=recommendation_type,
            title=title,
            description=description,
            estimated_savings_usd=estimated_savings_usd,
            ticket_id=ticket_id,
        )
        self.db.add(rec)
        self.db.commit()
        self.db.refresh(rec)
        return rec

    def list_recommendations(self, limit: int = 50) -> list[models.OptimizationRecommendation]:
        return list(
            self.db.scalars(
                select(models.OptimizationRecommendation)
                .order_by(models.OptimizationRecommendation.created_at.desc())
                .limit(limit)
            ).all()
        )

    def get_or_create_session(self, session_id: str) -> models.ChatbotSession:
        session = self.db.scalar(
            select(models.ChatbotSession).where(models.ChatbotSession.session_id == session_id)
        )
        if session:
            return session
        session = models.ChatbotSession(session_id=session_id, messages=[])
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def append_message(self, session_id: str, role: str, content: str) -> None:
        session = self.get_or_create_session(session_id)
        messages = list(session.messages or [])
        messages.append({"role": role, "content": content})
        session.messages = messages
        self.db.commit()

    def save_agent_run(self, run: models.AgentRun) -> models.AgentRun:
        self.db.add(run)
        self.db.commit()
        self.db.refresh(run)
        return run

    def save_tool_call(self, call: models.ToolCall) -> models.ToolCall:
        self.db.add(call)
        self.db.commit()
        self.db.refresh(call)
        return call

    def list_agent_runs(self, limit: int = 50) -> list[models.AgentRun]:
        return list(
            self.db.scalars(
                select(models.AgentRun).order_by(models.AgentRun.created_at.desc()).limit(limit)
            ).all()
        )

    def list_tool_calls(self, limit: int = 100) -> list[models.ToolCall]:
        return list(
            self.db.scalars(
                select(models.ToolCall).order_by(models.ToolCall.created_at.desc()).limit(limit)
            ).all()
        )

    def get_session(self, session_id: str) -> models.ChatbotSession | None:
        return self.db.scalar(
            select(models.ChatbotSession).where(models.ChatbotSession.session_id == session_id)
        )

    def list_rag_documents(self) -> list[models.RagDocument]:
        return list(self.db.scalars(select(models.RagDocument)).all())

    def save_evaluation(self, result: models.EvaluationResult) -> models.EvaluationResult:
        self.db.add(result)
        self.db.commit()
        self.db.refresh(result)
        return result

    def list_evaluations(self, limit: int = 50) -> list[models.EvaluationResult]:
        return list(
            self.db.scalars(
                select(models.EvaluationResult)
                .order_by(models.EvaluationResult.created_at.desc())
                .limit(limit)
            ).all()
        )
