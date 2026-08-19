"""Unit tests for reconciliation and nonce replay protection."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.crypto import export_public_key_bytes, generate_key_pair, sign_payload
from app.models import TransactionStatus, User
from app.schemas import PaymentPayload, ReconcileRequest, SignedPaymentEnvelope
from app.services import reconcile_transactions


def test_replayed_nonce_is_rejected(session: Session, merchant: object, student: User) -> None:
    """The service should reject a transaction whose nonce has already been consumed."""

    del merchant
    key_pair = generate_key_pair()
    student.public_key = export_public_key_bytes(key_pair.public_key)
    session.add(student)
    session.commit()

    first_payload = PaymentPayload(
        student_college_id="STU-001",
        merchant_college_id="MERCH-001",
        amount_paise=1_000,
        nonce=1,
        timestamp=datetime.now(UTC),
    )
    first_request = ReconcileRequest(
        merchant_device_id="device-001",
        transactions=[
            SignedPaymentEnvelope(
                payload=first_payload,
                signature=sign_payload(key_pair.private_key, first_payload),
            )
        ],
    )

    first_result = reconcile_transactions(session, first_request)
    session.refresh(student)

    assert first_result[0].status == TransactionStatus.SETTLED.value
    assert student.last_seen_nonce == 1

    replay_request = ReconcileRequest(
        merchant_device_id="device-001",
        transactions=[
            SignedPaymentEnvelope(
                payload=first_payload,
                signature=sign_payload(key_pair.private_key, first_payload),
            )
        ],
    )

    replay_result = reconcile_transactions(session, replay_request)
    session.refresh(student)

    assert replay_result[0].status == "rejected"
    assert "Replay detected" in replay_result[0].detail
    assert student.last_seen_nonce == 1
