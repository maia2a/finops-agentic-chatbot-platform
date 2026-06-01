from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: str = Field(..., min_length=3, max_length=64)
    message: str = Field(..., min_length=1, max_length=4000)


class RetrievedSource(BaseModel):
    id: str | None = None
    content: str
    metadata: dict = {}
    score: float | None = None


class DownstreamAction(BaseModel):
    type: str
    details: dict = {}


class ChatResponse(BaseModel):
    answer: str
    intent: str
    tools_used: list[str]
    retrieved_sources: list[dict]
    downstream_actions: list[dict]
    agent_run_id: str | None = None
    evaluation_score: float | None = None
    fallback_used: bool = False
