"""SQLAlchemy models for the campus wallet ledger."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from sqlalchemy import DateTime, ForeignKey, Integer, LargeBinary, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class UserRole(str, Enum):
    """Supported user roles."""

    STUDENT = "student"
    ADMIN = "admin"


class TransactionStatus(str, Enum):
    """Lifecycle states for a transaction."""

    SETTLED = "settled"
    FLAGGED = "flagged"
    PENDING = "pending"


class User(Base):
    """Registered student or admin user."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    college_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(128))
    pin_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(32), default=UserRole.STUDENT.value)
    balance_paise: Mapped[int] = mapped_column(Integer, default=0)
    last_seen_nonce: Mapped[int] = mapped_column(Integer, default=0)
    public_key: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    sent_transactions: Mapped[list[Transaction]] = relationship(
        back_populates="student",
        foreign_keys="Transaction.student_id",
    )
    topups: Mapped[list[TopUp]] = relationship(back_populates="student")


class Merchant(Base):
    """Registered merchant POS device and account metadata."""

    __tablename__ = "merchants"

    id: Mapped[int] = mapped_column(primary_key=True)
    college_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(128))
    pin_hash: Mapped[str] = mapped_column(String(255))
    device_id: Mapped[str] = mapped_column(String(128), unique=True)
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    transactions: Mapped[list[Transaction]] = relationship(back_populates="merchant")


class Transaction(Base):
    """Ledger entry for a student-to-merchant payment."""

    __tablename__ = "transactions"
    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True, nullable=True)
    merchant_id: Mapped[int] = mapped_column(ForeignKey("merchants.id"), index=True)
    amount_paise: Mapped[int] = mapped_column(Integer)
    nonce: Mapped[int] = mapped_column(Integer, index=True)
    qr_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    signature: Mapped[bytes] = mapped_column(LargeBinary)
    payload_json: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String(32), default=TransactionStatus.PENDING.value)
    note: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    student: Mapped[User | None] = relationship(back_populates="sent_transactions")
    merchant: Mapped[Merchant] = relationship(back_populates="transactions")


class TopUp(Base):
    """Manual balance adjustment created by admins or office staff."""

    __tablename__ = "topups"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    amount_paise: Mapped[int] = mapped_column(Integer)
    reason: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    student: Mapped[User] = relationship(back_populates="topups")
