
import logging

from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status
)

from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from backend.app.db.session import SessionLocal

from backend.app.schemas.transaction import (
    TransactionCreate,
    TransactionResponse,
    TransactionListResponse,
    TransactionStatusUpdate,
    TransactionStatus,
    TransactionType
)

from backend.app.services.transaction_service import (
    TransactionService
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/transactions",
    tags=["Financial Transactions"]
)


def get_db():

    with SessionLocal() as db:
        yield db


def database_error(error):

    logger.error(
        "Transaction database operation failed",
        exc_info=error
    )

    return HTTPException(
        status_code=500,
        detail="Database operation failed"
    )


@router.post(
    "",
    response_model=TransactionResponse,
    status_code=status.HTTP_201_CREATED
)
def create_transaction(
    data: TransactionCreate,
    db: Session = Depends(get_db)
):

    try:
        return TransactionService.create_transaction(
            db, data
        )

    except SQLAlchemyError as error:
        raise database_error(error) from error


@router.get(
    "",
    response_model=TransactionListResponse
)
def list_transactions(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),

    account_id: str | None = Query(
        None, min_length=1, max_length=50
    ),

    transaction_status: TransactionStatus | None = Query(
        None, alias="status"
    ),

    currency: str | None = Query(
        None, pattern=r"^[A-Z]{3}$"
    ),

    transaction_type: TransactionType | None = None,

    min_amount: Decimal | None = Query(None, ge=0),
    max_amount: Decimal | None = Query(None, ge=0),

    start_date: datetime | None = None,
    end_date: datetime | None = None,

    sort_by: Literal[
        "amount",
        "created_at",
        "transaction_timestamp"
    ] = "transaction_timestamp",

    sort_order: Literal["asc", "desc"] = "desc",

    db: Session = Depends(get_db)
):

    if (
        min_amount is not None
        and max_amount is not None
        and min_amount > max_amount
    ):
        raise HTTPException(
            status_code=422,
            detail="min_amount cannot exceed max_amount"
        )

    for value in (start_date, end_date):

        if value is not None and (
            value.tzinfo is None
            or value.utcoffset() is None
        ):
            raise HTTPException(
                status_code=422,
                detail="Dates must include timezone information"
            )

    if (
        start_date is not None
        and end_date is not None
        and start_date > end_date
    ):
        raise HTTPException(
            status_code=422,
            detail="start_date cannot exceed end_date"
        )

    try:
        return TransactionService.list_transactions(
            db=db,
            page=page,
            page_size=page_size,
            account_id=account_id,
            status=(
                transaction_status.value
                if transaction_status else None
            ),
            currency=currency,
            transaction_type=(
                transaction_type.value
                if transaction_type else None
            ),
            min_amount=min_amount,
            max_amount=max_amount,
            start_date=start_date,
            end_date=end_date,
            sort_by=sort_by,
            sort_order=sort_order
        )

    except SQLAlchemyError as error:
        raise database_error(error) from error


@router.get("/statistics")
def get_statistics(
    currency: str = Query(
        "INR", pattern=r"^[A-Z]{3}$"
    ),
    db: Session = Depends(get_db)
):

    try:
        return TransactionService.get_statistics(
            db, currency
        )

    except SQLAlchemyError as error:
        raise database_error(error) from error


@router.get(
    "/account/{account_id}",
    response_model=TransactionListResponse
)
def get_account_transactions(
    account_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):

    try:
        return TransactionService.list_transactions(
            db=db,
            account_id=account_id,
            page=page,
            page_size=page_size
        )

    except SQLAlchemyError as error:
        raise database_error(error) from error


@router.get(
    "/{transaction_id}",
    response_model=TransactionResponse
)
def get_transaction(
    transaction_id: UUID,
    db: Session = Depends(get_db)
):

    try:
        transaction = TransactionService.get_transaction(
            db, transaction_id
        )

    except SQLAlchemyError as error:
        raise database_error(error) from error

    if transaction is None:
        raise HTTPException(
            status_code=404,
            detail="Transaction not found"
        )

    return transaction


@router.patch(
    "/{transaction_id}/status",
    response_model=TransactionResponse
)
def update_transaction_status(
    transaction_id: UUID,
    data: TransactionStatusUpdate,
    db: Session = Depends(get_db)
):

    try:
        transaction = TransactionService.update_status(
            db,
            transaction_id,
            data.status
        )

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        ) from error

    except SQLAlchemyError as error:
        raise database_error(error) from error

    if transaction is None:
        raise HTTPException(
            status_code=404,
            detail="Transaction not found"
        )

    return transaction
