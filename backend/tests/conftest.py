import os
os.environ["DATABASE_URL"] = "sqlite:///./test_resolveiq.db"
os.environ["SECRET_KEY"] = "resolveiq-test-only-secret-key-please-change"
os.environ["APP_ENV"] = "test"

import pytest
from app.database import Base, engine, SessionLocal
from app.main import app
from app.models import User
from app.security import hash_password, create_access_token
from fastapi.testclient import TestClient

@pytest.fixture(autouse=True)
def isolated_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        db.add(User(id=1, email="admin@test.local",
                    hashed_password=hash_password("TestAdminPassword123!"),
                    role="admin", is_active=True))
        db.commit()
    yield

@pytest.fixture
def admin_client():
    token = create_access_token("1")
    with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as test_client:
        yield test_client
