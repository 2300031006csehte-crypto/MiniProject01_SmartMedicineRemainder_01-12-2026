"""Shared pytest fixtures for MediPal backend tests."""

import os
import uuid
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["SUPABASE_JWT_SECRET"] = "test-jwt-secret-for-medipal-tests-only-32bytes"
os.environ["SUPABASE_URL"] = "https://example.supabase.co"
os.environ["SUPABASE_ANON_KEY"] = "test-anon-key"
os.environ["GEMINI_API_KEY"] = ""
os.environ["GEMINI_MODEL"] = "gemini-3.5-flash-lite"
os.environ["REMINDER_GRACE_MINUTES"] = "60"

from app.config import get_settings  # noqa: E402
from app.core.rate_limit import rate_limiter  # noqa: E402
from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models.caregiver import Caregiver  # noqa: E402
from app.models.patient import Patient  # noqa: E402
from app.models.user import Profile  # noqa: E402

get_settings.cache_clear()

TEST_JWT_SECRET = os.environ["SUPABASE_JWT_SECRET"]


def make_jwt(user_id: uuid.UUID, email: str, role: str = "patient") -> str:
    payload = {
        "sub": str(user_id),
        "email": email,
        "aud": "authenticated",
        "role": "authenticated",
        "user_metadata": {"role": role},
        "exp": datetime.now(timezone.utc) + timedelta(hours=2),
    }
    return jwt.encode(payload, TEST_JWT_SECRET, algorithm="HS256")


@pytest.fixture()
def db_session() -> Session:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session: Session) -> TestClient:
    rate_limiter.clear()

    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def patient_user(db_session: Session) -> dict:
    uid = uuid.uuid4()
    profile = Profile(
        id=uid,
        full_name="Eleanor Vance",
        email="eleanor@example.com",
        phone="555-0101",
        role="patient",
        timezone="UTC",
    )
    db_session.add(profile)
    db_session.flush()
    patient = Patient(profile_id=uid)
    db_session.add(patient)
    db_session.commit()
    db_session.refresh(patient)
    token = make_jwt(uid, profile.email, "patient")
    return {
        "profile": profile,
        "patient": patient,
        "token": token,
        "headers": {"Authorization": f"Bearer {token}"},
    }


@pytest.fixture()
def second_patient_user(db_session: Session) -> dict:
    uid = uuid.uuid4()
    profile = Profile(
        id=uid,
        full_name="Arthur Pendelton",
        email="arthur@example.com",
        phone="555-0102",
        role="patient",
        timezone="UTC",
    )
    db_session.add(profile)
    db_session.flush()
    patient = Patient(profile_id=uid)
    db_session.add(patient)
    db_session.commit()
    db_session.refresh(patient)
    token = make_jwt(uid, profile.email, "patient")
    return {
        "profile": profile,
        "patient": patient,
        "token": token,
        "headers": {"Authorization": f"Bearer {token}"},
    }


@pytest.fixture()
def caregiver_user(db_session: Session) -> dict:
    uid = uuid.uuid4()
    profile = Profile(
        id=uid,
        full_name="Clara Vance",
        email="clara@example.com",
        phone="555-0199",
        role="caregiver",
        timezone="UTC",
    )
    db_session.add(profile)
    db_session.flush()
    caregiver = Caregiver(profile_id=uid)
    db_session.add(caregiver)
    db_session.commit()
    db_session.refresh(caregiver)
    token = make_jwt(uid, profile.email, "caregiver")
    return {
        "profile": profile,
        "caregiver": caregiver,
        "token": token,
        "headers": {"Authorization": f"Bearer {token}"},
    }
