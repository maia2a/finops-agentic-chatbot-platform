import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.api.routes import (
    chat_routes,
    evaluation_routes,
    health_routes,
    rag_routes,
    recommendation_routes,
)
from src.config import get_settings
from src.database.seed import run_seed
from src.database.session import get_session_factory, init_db
from src.domain.rag.vector_store import sync_db_chunks_to_vector_store
from src.shared.errors import SecurityError, ValidationError
from src.shared.logging import configure_logging, get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    init_db()
    db = get_session_factory()()
    try:
        run_seed(db)
        if os.getenv("SKIP_RAG_INDEX", "").lower() != "true":
            sync_db_chunks_to_vector_store(db)
    finally:
        db.close()
    logger.info("application_started", environment=settings.environment)
    yield


def create_app() -> FastAPI:
    get_settings()
    app = FastAPI(
        title="FinOps Agentic Chatbot Platform",
        description="Enterprise FinOps chatbot with agentic workflow, RAG, tools, and evaluation",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health_routes.router)
    app.include_router(chat_routes.router)
    app.include_router(rag_routes.router)
    app.include_router(evaluation_routes.router)
    app.include_router(recommendation_routes.router)

    @app.exception_handler(SecurityError)
    async def security_error_handler(_request: Request, exc: SecurityError):
        return JSONResponse(status_code=400, content={"detail": exc.message, "code": exc.code})

    @app.exception_handler(ValidationError)
    async def validation_error_handler(_request: Request, exc: ValidationError):
        return JSONResponse(status_code=422, content={"detail": exc.message, "code": exc.code})

    return app


app = create_app()
