"""Payment endpoints."""
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import Pagination, paginated_response, pagination_params
from src.core.database import get_db
from src.core.security import get_current_user
from src.models.payment import PaymentMethod
from src.models.user import User
from src.schemas.common import Paginated
from src.schemas.payment import PaymentCreate, PaymentOut
from src.services.payment import PaymentService

router = APIRouter(prefix="/payments", tags=["Payments"])


@router.get("/", response_model=Paginated[PaymentOut])
async def list_payments(
    invoice_id: Optional[int] = Query(None),
    method: Optional[PaymentMethod] = Query(None),
    pagination: Pagination = Depends(pagination_params),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    items, total = await PaymentService(db).list(
        current_user.id,
        pagination.skip,
        pagination.limit,
        invoice_id,
        method.value if method else None,
    )
    return paginated_response(items, total, pagination)


@router.post("/", response_model=PaymentOut, status_code=status.HTTP_201_CREATED)
async def create_payment(
    data: PaymentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await PaymentService(db).create(current_user.id, data)


@router.get("/{payment_id}", response_model=PaymentOut)
async def get_payment(
    payment_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await PaymentService(db).get_or_404(current_user.id, payment_id)


@router.delete("/{payment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_payment(
    payment_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await PaymentService(db).delete(current_user.id, payment_id)
