"""Product endpoints."""
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import Pagination, paginated_response, pagination_params
from src.core.database import get_db
from src.core.security import get_current_user
from src.models.user import User
from src.schemas.common import Paginated
from src.schemas.product import ProductCreate, ProductOut, ProductUpdate
from src.services.product import ProductService

router = APIRouter(prefix="/products", tags=["Products"])


@router.get("/", response_model=Paginated[ProductOut])
async def list_products(
    search: Optional[str] = Query(None, description="Search name/description"),
    is_active: Optional[bool] = Query(None),
    pagination: Pagination = Depends(pagination_params),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    items, total = await ProductService(db).list(
        current_user.id, pagination.skip, pagination.limit, search, is_active
    )
    return paginated_response(items, total, pagination)


@router.post("/", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
async def create_product(
    data: ProductCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await ProductService(db).create(current_user.id, data)


@router.get("/{product_id}", response_model=ProductOut)
async def get_product(
    product_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await ProductService(db).get_or_404(current_user.id, product_id)


@router.put("/{product_id}", response_model=ProductOut)
async def update_product(
    product_id: int,
    data: ProductUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await ProductService(db).update(current_user.id, product_id, data)


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await ProductService(db).delete(current_user.id, product_id)
