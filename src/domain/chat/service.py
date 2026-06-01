from sqlalchemy.orm import Session

from src.domain.agents.workflow import AgentWorkflow
from src.domain.chat.schemas import ChatRequest, ChatResponse
from src.shared.security import check_rate_limit, sanitize_user_input


class ChatService:
    def __init__(self, db: Session):
        self.db = db
        self.workflow = AgentWorkflow(db)

    def chat(self, request: ChatRequest, client_key: str = "default") -> ChatResponse:
        check_rate_limit(client_key)
        message = sanitize_user_input(request.message)
        result = self.workflow.run(request.session_id, message)
        return ChatResponse(**result)
