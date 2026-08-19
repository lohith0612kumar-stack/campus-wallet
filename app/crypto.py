"""Helpers for canonicalizing, signing, and verifying QR payloads."""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from app.schemas import PaymentPayload


@dataclass(slots=True)
class KeyPair:
    """In-memory Ed25519 key pair used by tests and bootstrap flows."""

    private_key: Ed25519PrivateKey
    public_key: Ed25519PublicKey


def canonicalize_payload(payload: PaymentPayload) -> bytes:
    """Return a deterministic JSON byte representation for signing."""

    serialized: str = json.dumps(
        payload.model_dump(mode="json"),
        sort_keys=True,
        separators=(",", ":"),
    )
    return serialized.encode("utf-8")


def generate_key_pair() -> KeyPair:
    """Generate a fresh Ed25519 key pair."""

    private_key: Ed25519PrivateKey = Ed25519PrivateKey.generate()
    public_key: Ed25519PublicKey = private_key.public_key()
    return KeyPair(private_key=private_key, public_key=public_key)


def sign_payload(private_key: Ed25519PrivateKey, payload: PaymentPayload) -> str:
    """Sign a payment payload and return a base64-encoded signature."""

    signature: bytes = private_key.sign(canonicalize_payload(payload))
    return base64.b64encode(signature).decode("ascii")


def verify_payload_signature(
    public_key_bytes: bytes,
    payload: PaymentPayload,
    signature_b64: str,
) -> bool:
    """Verify a base64-encoded Ed25519 signature against a canonical payload."""

    signature: bytes = base64.b64decode(signature_b64.encode("ascii"))
    public_key: Ed25519PublicKey = Ed25519PublicKey.from_public_bytes(public_key_bytes)
    try:
        public_key.verify(signature, canonicalize_payload(payload))
    except InvalidSignature:
        return False
    return True


def export_public_key_bytes(public_key: Ed25519PublicKey) -> bytes:
    """Serialize a public key into raw 32-byte form for storage."""

    return public_key.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
