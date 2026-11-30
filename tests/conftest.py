import os

os.environ.setdefault("JWT_SECRET", "test-jwt-secret-for-auth-tests")

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlalchemy.pool import StaticPool

from backend.auth_routes import rate_limiter
from backend.db import get_session
from backend.main import create_app
from backend.models import User


@pytest.fixture
def session() -> Session:
    test_engine = create_engine(
        "sqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    SQLModel.metadata.create_all(test_engine)
    with Session(test_engine) as test_session:
        yield test_session
    test_engine.dispose()


@pytest.fixture
def backend_app(session: Session):
    app = create_app()
    rate_limiter.clear()
    app.dependency_overrides[get_session] = lambda: session
    yield app
    rate_limiter.clear()
    app.dependency_overrides.clear()


@pytest.fixture
def client(backend_app):
    return TestClient(backend_app)


@pytest.fixture
def registered_user(client: TestClient, session: Session) -> dict[str, str]:
    credentials = {"email": "ana@example.com", "password": "Secret123"}
    response = client.post("/register", json=credentials)
    assert response.status_code == 201
    return {**credentials, "id": response.json()["id"]}
