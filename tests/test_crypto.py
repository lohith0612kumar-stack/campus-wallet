"""Unit tests for Ed25519 payload signing and verification."""

from __future__ import annotations

from datetime import UTC, datetime

from app.crypto import export_public_key_bytes, generate_key_pair, sign_payload, verify_payload_signature
from app.schemas import PaymentPayload


def test_valid_signature_passes() -> None:
    """A correctly signed payload should verify successfully."""

    key_pair = generate_key_pair()
    payload = PaymentPayload(
        student_college_id="STU-001",
        merchant_college_id="MERCH-001",
        amount_paise=5_000,
        nonce=1,
        timestamp=datetime.now(UTC),
    )

    signature = sign_payload(key_pair.private_key, payload)

    assert verify_payload_signature(export_public_key_bytes(key_pair.public_key), payload, signature) is True


def test_tampered_payload_fails_verification() -> None:
    """Changing any signed field should invalidate the signature."""

    key_pair = generate_key_pair()
    original_payload = PaymentPayload(
        student_college_id="STU-001",
        merchant_college_id="MERCH-001",
        amount_paise=5_000,
        nonce=1,
        timestamp=datetime.now(UTC),
    )
    tampered_payload = original_payload.model_copy(update={"amount_paise": 9_999})

    signature = sign_payload(key_pair.private_key, original_payload)

    assert verify_payload_signature(
        export_public_key_bytes(key_pair.public_key),
        tampered_payload,
        signature,
    ) is False
