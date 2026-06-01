import os
import tempfile
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

os.environ["ENVIRONMENT"] = "test"
os.environ["LLM_PROVIDER"] = "mock"
os.environ["DATABASE_URL"] = "sqlite:///./test_finops.db"
os.environ["CHROMA_PERSIST_DIR"] = tempfile.mkdtemp(prefix="chroma_test_")
os.environ["SKIP_RAG_INDEX"] = "false"

from src.database.base import Base  # noqa: E402
from src.database.seed import run_seed  # noqa: E402
from src.domain.rag.vector_store import sync_db_chunks_to_vector_store  # noqa: E402
from src.main import create_app  # noqa: E402
from src.shared.security import reset_rate_limits  # noqa: E402


@pytest.fixture(scope="session")
def engine():
    test_db = Path("./test_finops.db")
    if test_db.exists():
        test_db.unlink()
    eng = create_engine(os.environ["DATABASE_URL"], connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=eng)
    return eng


@pytest.fixture
def db_session(engine) -> Generator[Session, None, None]:
    SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    session = SessionLocal()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    run_seed(session)
    sync_db_chunks_to_vector_store(session)
    yield session
    session.close()


@pytest.fixture
def client(db_session, monkeypatch) -> Generator[TestClient, None, None]:
    reset_rate_limits()

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app = create_app()
    from src.database import session as db_module

    monkeypatch.setattr(db_module, "get_session_factory", lambda: sessionmaker(bind=db_session.get_bind()))
    app.dependency_overrides[db_module.get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
