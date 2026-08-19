"""Pydantic schemas for request and response payloads."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PaymentPayload(BaseModel):
    """Canonical data embedded in a student's signed QR payload."""

    student_college_id: str = Field(min_length=1, max_length=64)
    merchant_college_id: str = Field(min_length=1, max_length=64)
    amount_paise: int = Field(gt=0)
    nonce: int = Field(gt=0)
    timestamp: datetime


class SignedPaymentEnvelope(BaseModel):
    """Payment payload plus detached Ed25519 signature."""

    payload: PaymentPayload
    signature: str


class ReconcileRequest(BaseModel):
    """Batch of transactions uploaded by a merchant after reconnecting."""

    merchant_device_id: str = Field(min_length=1, max_length=128)
    transactions: list[SignedPaymentEnvelope]


class ReconcileResultItem(BaseModel):
    """Result of validating and applying a single reconciled transaction."""

    nonce: int
    status: str
    detail: str


class ReconcileResponse(BaseModel):
    """Aggregate response for a reconciliation batch."""

    results: list[ReconcileResultItem]


class TopUpRequest(BaseModel):
    """Input payload for topping up a student's wallet balance."""

    college_id: str = Field(min_length=1, max_length=64)
    amount_paise: int = Field(gt=0)
    reason: str = Field(min_length=1, max_length=255)


class TopUpResponse(BaseModel):
    """Response payload returned after a successful top-up."""

    college_id: str
    new_balance_paise: int
    topup_amount_paise: int
    reason: str


class UserPublicView(BaseModel):
    """Minimal user representation suitable for API responses."""

    model_config = ConfigDict(from_attributes=True)

    college_id: str
    balance_paise: int
    last_seen_nonce: int
