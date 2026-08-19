"""Business logic for wallet reconciliation and ledger updates."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.config import settings
from app.crypto import canonicalize_payload, verify_payload_signature
from app.models import Merchant, TopUp, Transaction, TransactionStatus, User
from app.schemas import ReconcileRequest, ReconcileResultItem, TopUpRequest, TopUpResponse


@dataclass(slots=True)
class ReconcileDecision:
    """Internal representation of a reconciliation outcome."""

    status: str
    detail: str


def _utc_now() -> datetime:
    """Return the current time in UTC."""

    return datetime.now(UTC)


def _validate_timestamp(timestamp: datetime) -> bool:
    """Check whether the payload timestamp is within the allowed skew window."""

    payload_time: datetime = timestamp.astimezone(UTC)
    age_seconds: float = abs((_utc_now() - payload_time).total_seconds())
    return age_seconds <= settings.allowed_timestamp_skew_seconds


def reconcile_transactions(session: Session, request: ReconcileRequest) -> list[ReconcileResultItem]:
    """Validate a merchant batch and apply accepted transactions to the ledger."""

    merchant: Merchant | None = session.query(Merchant).filter_by(device_id=request.merchant_device_id).one_or_none()
    if merchant is None:
        raise ValueError("Unknown merchant device.")

    results: list[ReconcileResultItem] = []

    for envelope in request.transactions:
        payload = envelope.payload
        student: User | None = (
            session.query(User).filter_by(college_id=payload.student_college_id).one_or_none()
        )
        decision: ReconcileDecision

        if student is None or student.public_key is None:
            decision = ReconcileDecision("flagged", "Student key is not registered.")
        elif payload.merchant_college_id != merchant.college_id:
            decision = ReconcileDecision("flagged", "Merchant mismatch in signed payload.")
        elif not _validate_timestamp(payload.timestamp):
            decision = ReconcileDecision("flagged", "Timestamp skew exceeds allowed window.")
        elif not verify_payload_signature(student.public_key, payload, envelope.signature):
            decision = ReconcileDecision("flagged", "Signature verification failed.")
        elif payload.nonce <= student.last_seen_nonce:
            decision = ReconcileDecision("rejected", "Replay detected: nonce is not strictly greater.")
        elif student.balance_paise < payload.amount_paise:
            decision = ReconcileDecision("flagged", "Insufficient balance at reconciliation time.")
        else:
            student.balance_paise -= payload.amount_paise
            student.last_seen_nonce = payload.nonce
            student.last_synced_at = _utc_now()
            decision = ReconcileDecision("settled", "Transaction accepted and applied.")

        transaction = Transaction(
            student_id=student.id if student is not None else None,
            merchant_id=merchant.id,
            amount_paise=payload.amount_paise,
            nonce=payload.nonce,
            qr_timestamp=payload.timestamp,
            signature=envelope.signature.encode("ascii"),
            payload_json=canonicalize_payload(payload).decode("utf-8"),
            status=decision.status,
            note=decision.detail,
        )
        session.add(transaction)
        results.append(
            ReconcileResultItem(
                nonce=payload.nonce,
                status=decision.status,
                detail=decision.detail,
            )
        )

    session.commit()
    return results


def top_up_wallet(session: Session, request: TopUpRequest) -> TopUpResponse:
    """Credit a student's wallet and record the top-up event."""

    student: User | None = session.query(User).filter_by(college_id=request.college_id).one_or_none()
    if student is None:
        raise ValueError("Student not found.")

    student.balance_paise += request.amount_paise
    topup = TopUp(user_id=student.id, amount_paise=request.amount_paise, reason=request.reason)
    session.add(topup)
    session.commit()
    session.refresh(student)

    return TopUpResponse(
        college_id=student.college_id,
        new_balance_paise=student.balance_paise,
        topup_amount_paise=request.amount_paise,
        reason=request.reason,
    )
