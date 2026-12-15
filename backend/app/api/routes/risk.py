import logging

from typing import Literal
from uuid import UUID

from fastapi import (
    APIRouter, Depends, HTTPException, Query
)

from sqlalchemy.orm import Session

from backend.app.db.session import SessionLocal

from backend.app.schemas.risk import (
    RiskAssessmentRequest,
    AlertUpdateRequest,
    ReconciliationRequest
)

from backend.app.services.risk_service import RiskService


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/risk",
    tags=["Financial Risk Management"]
)


def get_db():

    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


def execute_service(function, *args, **kwargs):

    try:
        return function(*args, **kwargs)

    except LookupError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except FileNotFoundError:
        raise HTTPException(
            status_code=503,
            detail="Fraud model unavailable"
        )

    except Exception:
        logger.exception("Risk service operation failed")

        raise HTTPException(
            status_code=500,
            detail="Financial risk operation failed"
        )


@router.post("/assess", status_code=201)
def assess_transaction(
    request: RiskAssessmentRequest,
    db: Session = Depends(get_db)
):
    return execute_service(
        RiskService.assess_transaction, db, request
    )


@router.get("/assessments")
def list_assessments(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    return execute_service(
        RiskService.list_assessments,
        db, page, page_size
    )


@router.get("/alerts")
def list_alerts(
    status: Literal[
        "OPEN", "INVESTIGATING",
        "RESOLVED", "FALSE_POSITIVE"
    ] | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    return execute_service(
        RiskService.list_alerts,
        db, status, page, page_size
    )


@router.patch("/alerts/{alert_id}")
def update_alert(
    alert_id: UUID,
    request: AlertUpdateRequest,
    db: Session = Depends(get_db)
):
    return execute_service(
        RiskService.update_alert,
        db, alert_id, request
    )


@router.post("/reconcile", status_code=201)
def reconcile_transaction(
    request: ReconciliationRequest,
    db: Session = Depends(get_db)
):
    return execute_service(
        RiskService.reconcile_transaction,
        db, request
    )


@router.get("/reconciliations")
def list_reconciliations(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    return execute_service(
        RiskService.list_reconciliations,
        db, page, page_size
    )


@router.get("/analytics")
def get_analytics(
    currency: str = Query(
        "INR", pattern=r"^[A-Z]{3}$"
    ),
    db: Session = Depends(get_db)
):
    return execute_service(
        RiskService.get_analytics,
        db, currency
    )