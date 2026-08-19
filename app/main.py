"""FastAPI entrypoint for the campus wallet backend."""

from fastapi import Depends, FastAPI, HTTPException, status
from sqlalchemy.orm import Session

from app.db import Base, engine, get_db_session
from app.schemas import ReconcileRequest, ReconcileResponse, TopUpRequest, TopUpResponse
from app.services import reconcile_transactions, top_up_wallet

app = FastAPI(title="Campus Offline Wallet Backend", version="0.1.0")


@app.on_event("startup")
def on_startup() -> None:
    """Create database tables for local development environments."""

    Base.metadata.create_all(bind=engine)


@app.get("/health")
def health_check() -> dict[str, str]:
    """Return a simple health response."""

    return {"status": "ok"}


@app.post("/admin/topups", response_model=TopUpResponse, status_code=status.HTTP_201_CREATED)
def create_topup(request: TopUpRequest, session: Session = Depends(get_db_session)) -> TopUpResponse:
    """Credit a student's balance from the admin panel."""

    try:
        return top_up_wallet(session, request)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@app.post("/transactions/reconcile", response_model=ReconcileResponse)
def reconcile_batch(
    request: ReconcileRequest,
    session: Session = Depends(get_db_session),
) -> ReconcileResponse:
    """Validate and apply a merchant's offline transaction batch."""

    try:
        results = reconcile_transactions(session, request)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    return ReconcileResponse(results=results)
