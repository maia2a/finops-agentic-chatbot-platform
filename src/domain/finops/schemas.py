from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class CloudAccountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    provider: str
    account_id: str
    name: str


class CostRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    provider: str
    month: date
    amount_usd: float


class BudgetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    provider: str
    service_name: str | None
    month: date
    budget_usd: float
    team: str | None


class OptimizationRecommendationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: str | None
    agent_run_id: str | None
    provider: str
    recommendation_type: str
    title: str
    description: str
    estimated_savings_usd: float
    ticket_id: str | None
    status: str
    created_at: datetime


class AgentRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    agent_run_id: str
    session_id: str
    intent: str | None
    user_message: str
    answer: str | None
    tools_used: list
    evaluation_score: float | None
    fallback_used: bool
    latency_ms: float | None
    created_at: datetime


class ToolCallOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    agent_run_id: str
    tool_name: str
    input_payload: dict
    output_payload: dict
    latency_ms: float
    created_at: datetime


class EvaluationResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    question_id: str
    overall_score: float
    tool_selection_score: float
    context_relevance_score: float
    groundedness_score: float
    completeness_score: float
    fallback_correctness_score: float
    details: dict
    created_at: datetime
