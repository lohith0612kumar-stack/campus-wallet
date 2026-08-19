"""Shared pytest fixtures for backend tests."""

from __future__ import annotations

from collections.abc import Generator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base
from app.models import Merchant, User, UserRole


@pytest.fixture()
def session() -> Generator[Session, None, None]:
    """Create an isolated in-memory database session for each test."""

    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        future=True,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    testing_session = sessionmaker(bind=engine, autoflush=False, autocommit=False, class_=Session)
    db_session: Session = testing_session()
    try:
        yield db_session
    finally:
        db_session.close()


@pytest.fixture()
def merchant(session: Session) -> Merchant:
    """Insert a test merchant device into the database."""

    merchant = Merchant(
        college_id="MERCH-001",
        display_name="Campus Canteen",
        pin_hash="hashed-pin",
        device_id="device-001",
        is_active=True,
    )
    session.add(merchant)
    session.commit()
    session.refresh(merchant)
    return merchant


@pytest.fixture()
def student(session: Session) -> User:
    """Insert a test student account into the database."""

    student = User(
        college_id="STU-001",
        full_name="Test Student",
        pin_hash="hashed-pin",
        role=UserRole.STUDENT.value,
        balance_paise=50_00,
        last_seen_nonce=0,
    )
    session.add(student)
    session.commit()
    session.refresh(student)
    return student
