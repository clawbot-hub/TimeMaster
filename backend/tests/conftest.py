import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

# Set fake VAPID keys before importing app modules so Settings loads them
os.environ.setdefault("VAPID_PUBLIC_KEY", "BFakePublicKeyForTesting1234567890ABCDEF==")
os.environ.setdefault("VAPID_PRIVATE_KEY", "FakePrivateKeyForTesting1234567890ABCDEF==")

import app.models  # noqa: F401 — registers all models on Base.metadata
from app.database import Base, get_db
from app.main import app


@pytest.fixture(scope="function")
def engine():
    # StaticPool ensures all connections share the same in-memory SQLite DB
    _engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(_engine)
    yield _engine
    Base.metadata.drop_all(_engine)
    _engine.dispose()


@pytest.fixture(scope="function")
def db(engine):
    session = Session(engine)
    yield session
    session.close()


@pytest.fixture(scope="function")
def client(db):
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
