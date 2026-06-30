"""Customer endpoints."""
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import Pagination, paginated_response, pagination_params
from src.core.database import get_db
from src.core.security import get_current_user
from src.models.user import User
from src.schemas.common import Paginated
from src.schemas.customer import CustomerCreate, CustomerOut, CustomerUpdate
from src.services.customer import CustomerService

router = APIRouter(prefix="/customers", tags=["Customers"])


@router.get("/", response_model=Paginated[CustomerOut])
async def list_customers(
    search: Optional[str] = Query(None, description="Search name/email/phone"),
    pagination: Pagination = Depends(pagination_params),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    items, total = await CustomerService(db).list(
        current_user.id, pagination.skip, pagination.limit, search
    )
    return paginated_response(items, total, pagination)


@router.post("/", response_model=CustomerOut, status_code=status.HTTP_201_CREATED)
async def create_customer(
    data: CustomerCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await CustomerService(db).create(current_user.id, data)


@router.get("/{customer_id}", response_model=CustomerOut)
async def get_customer(
    customer_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await CustomerService(db).get_or_404(current_user.id, customer_id)


@router.put("/{customer_id}", response_model=CustomerOut)
async def update_customer(
    customer_id: int,
    data: CustomerUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await CustomerService(db).update(current_user.id, customer_id, data)


@router.delete("/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_customer(
    customer_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await CustomerService(db).delete(current_user.id, customer_id)
