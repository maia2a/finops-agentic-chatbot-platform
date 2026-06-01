from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy.orm import Session

from src.database.session import get_db
from src.domain.chat.schemas import ChatRequest, ChatResponse
from src.domain.chat.service import ChatService
from src.domain.finops.repository import FinOpsRepository
from src.domain.finops.schemas import AgentRunOut, ToolCallOut
from src.shared.logging import new_request_id
from src.shared.responses import APIResponse

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    http_request: Request,
    db: Session = Depends(get_db),
    x_client_id: str | None = Header(default=None),
):
    new_request_id()
    client_key = x_client_id or http_request.client.host if http_request.client else "default"
    service = ChatService(db)
    return service.chat(request, client_key=client_key)


@router.get("/sessions/{session_id}")
def get_session(session_id: str, db: Session = Depends(get_db)):
    repo = FinOpsRepository(db)
    session = repo.get_session(session_id)
    if not session:
        return APIResponse(success=False, message="Session not found")
    return APIResponse(data={"session_id": session.session_id, "messages": session.messages})


@router.get("/agent-runs", response_model=list[AgentRunOut])
def list_agent_runs(db: Session = Depends(get_db)):
    repo = FinOpsRepository(db)
    return repo.list_agent_runs()


@router.get("/tool-calls", response_model=list[ToolCallOut])
def list_tool_calls(db: Session = Depends(get_db)):
    repo = FinOpsRepository(db)
    return repo.list_tool_calls()
