"""Subscription plan & subscription endpoints."""
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import Pagination, paginated_response, pagination_params
from src.core.database import get_db
from src.core.security import get_current_user
from src.models.subscription import SubscriptionStatus
from src.models.user import User
from src.schemas.common import Paginated
from src.schemas.subscription import (
    SubscriptionCreate,
    SubscriptionDetail,
    SubscriptionOut,
    SubscriptionPlanCreate,
    SubscriptionPlanOut,
    SubscriptionPlanUpdate,
    SubscriptionStatusUpdate,
    SubscriptionUpdate,
)
from src.services.subscription import (
    SubscriptionPlanService,
    SubscriptionService,
)

# ---------------------------------------------------------------- Plans router
plans_router = APIRouter(prefix="/subscription-plans", tags=["Subscription Plans"])


@plans_router.get("/", response_model=Paginated[SubscriptionPlanOut])
async def list_plans(
    search: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    pagination: Pagination = Depends(pagination_params),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    items, total = await SubscriptionPlanService(db).list(
        current_user.id, pagination.skip, pagination.limit, search, is_active
    )
    return paginated_response(items, total, pagination)


@plans_router.post("/", response_model=SubscriptionPlanOut, status_code=status.HTTP_201_CREATED)
async def create_plan(
    data: SubscriptionPlanCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await SubscriptionPlanService(db).create(current_user.id, data)


@plans_router.get("/{plan_id}", response_model=SubscriptionPlanOut)
async def get_plan(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await SubscriptionPlanService(db).get_or_404(current_user.id, plan_id)


@plans_router.put("/{plan_id}", response_model=SubscriptionPlanOut)
async def update_plan(
    plan_id: int,
    data: SubscriptionPlanUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await SubscriptionPlanService(db).update(current_user.id, plan_id, data)


@plans_router.delete("/{plan_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_plan(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await SubscriptionPlanService(db).delete(current_user.id, plan_id)


# -------------------------------------------------------- Subscriptions router
subs_router = APIRouter(prefix="/subscriptions", tags=["Subscriptions"])


@subs_router.get("/", response_model=Paginated[SubscriptionDetail])
async def list_subscriptions(
    status_filter: Optional[SubscriptionStatus] = Query(None, alias="status"),
    customer_id: Optional[int] = Query(None),
    plan_id: Optional[int] = Query(None),
    pagination: Pagination = Depends(pagination_params),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    items, total = await SubscriptionService(db).list(
        current_user.id,
        pagination.skip,
        pagination.limit,
        status_filter.value if status_filter else None,
        customer_id,
        plan_id,
    )
    return paginated_response(items, total, pagination)


@subs_router.post("/", response_model=SubscriptionDetail, status_code=status.HTTP_201_CREATED)
async def create_subscription(
    data: SubscriptionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await SubscriptionService(db).create(current_user.id, data)


@subs_router.get("/{subscription_id}", response_model=SubscriptionDetail)
async def get_subscription(
    subscription_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await SubscriptionService(db).get_or_404(current_user.id, subscription_id)


@subs_router.put("/{subscription_id}", response_model=SubscriptionDetail)
async def update_subscription(
    subscription_id: int,
    data: SubscriptionUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await SubscriptionService(db).update(current_user.id, subscription_id, data)


@subs_router.patch("/{subscription_id}/status", response_model=SubscriptionDetail)
async def change_subscription_status(
    subscription_id: int,
    data: SubscriptionStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await SubscriptionService(db).change_status(
        current_user.id, subscription_id, data.status
    )


@subs_router.delete("/{subscription_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_subscription(
    subscription_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await SubscriptionService(db).delete(current_user.id, subscription_id)
