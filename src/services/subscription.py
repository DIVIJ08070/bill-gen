"""Subscription plan & subscription business logic."""
from datetime import date, timedelta
from typing import List, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.subscription import (
    BillingInterval,
    Subscription,
    SubscriptionPlan,
    SubscriptionStatus,
)
from src.repositories.customer import CustomerRepository
from src.repositories.subscription import (
    SubscriptionPlanRepository,
    SubscriptionRepository,
)
from src.schemas.subscription import (
    SubscriptionCreate,
    SubscriptionPlanCreate,
    SubscriptionPlanUpdate,
    SubscriptionUpdate,
)

_INTERVAL_DAYS = {
    BillingInterval.DAILY.value: 1,
    BillingInterval.WEEKLY.value: 7,
    BillingInterval.MONTHLY.value: 30,
    BillingInterval.QUARTERLY.value: 90,
    BillingInterval.YEARLY.value: 365,
}

# Allowed subscription status transitions.
_SUB_TRANSITIONS: dict[str, set[str]] = {
    SubscriptionStatus.TRIALING.value: {
        SubscriptionStatus.ACTIVE.value,
        SubscriptionStatus.PAUSED.value,
        SubscriptionStatus.CANCELLED.value,
        SubscriptionStatus.EXPIRED.value,
    },
    SubscriptionStatus.ACTIVE.value: {
        SubscriptionStatus.PAUSED.value,
        SubscriptionStatus.CANCELLED.value,
        SubscriptionStatus.EXPIRED.value,
    },
    SubscriptionStatus.PAUSED.value: {
        SubscriptionStatus.ACTIVE.value,
        SubscriptionStatus.CANCELLED.value,
        SubscriptionStatus.EXPIRED.value,
    },
    SubscriptionStatus.CANCELLED.value: set(),
    SubscriptionStatus.EXPIRED.value: set(),
}


class SubscriptionPlanService:
    def __init__(self, db: AsyncSession):
        self.repo = SubscriptionPlanRepository(db)

    async def get_or_404(self, user_id: int, plan_id: int) -> SubscriptionPlan:
        plan = await self.repo.get(user_id, plan_id)
        if not plan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Subscription plan not found",
            )
        return plan

    async def list(
        self,
        user_id: int,
        skip: int,
        limit: int,
        search: Optional[str],
        is_active: Optional[bool],
    ) -> Tuple[List[SubscriptionPlan], int]:
        return await self.repo.list(user_id, skip, limit, search, is_active)

    async def create(self, user_id: int, data: SubscriptionPlanCreate) -> SubscriptionPlan:
        payload = data.model_dump()
        payload["billing_interval"] = payload["billing_interval"].value
        plan = SubscriptionPlan(user_id=user_id, **payload)
        return await self.repo.create(plan)

    async def update(
        self, user_id: int, plan_id: int, data: SubscriptionPlanUpdate
    ) -> SubscriptionPlan:
        plan = await self.get_or_404(user_id, plan_id)
        updates = data.model_dump(exclude_unset=True)
        if "billing_interval" in updates and updates["billing_interval"] is not None:
            updates["billing_interval"] = updates["billing_interval"].value
        for field, value in updates.items():
            setattr(plan, field, value)
        return await self.repo.update(plan)

    async def delete(self, user_id: int, plan_id: int) -> None:
        plan = await self.get_or_404(user_id, plan_id)
        if await self.repo.count_subscriptions(plan_id) > 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot delete a plan that has subscriptions",
            )
        await self.repo.delete(plan)


class SubscriptionService:
    def __init__(self, db: AsyncSession):
        self.repo = SubscriptionRepository(db)
        self.plans = SubscriptionPlanRepository(db)
        self.customers = CustomerRepository(db)

    async def get_or_404(self, user_id: int, subscription_id: int) -> Subscription:
        sub = await self.repo.get(user_id, subscription_id)
        if not sub:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Subscription not found"
            )
        return sub

    async def list(
        self,
        user_id: int,
        skip: int,
        limit: int,
        status_filter: Optional[str],
        customer_id: Optional[int],
        plan_id: Optional[int],
    ) -> Tuple[List[Subscription], int]:
        return await self.repo.list(
            user_id, skip, limit, status_filter, customer_id, plan_id
        )

    @staticmethod
    def _next_billing(start: date, interval: str, trial_days: int) -> date:
        anchor = start + timedelta(days=trial_days) if trial_days else start
        return anchor + timedelta(days=_INTERVAL_DAYS.get(interval, 30))

    async def create(self, user_id: int, data: SubscriptionCreate) -> Subscription:
        if not await self.customers.get(user_id, data.customer_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Customer {data.customer_id} not found",
            )
        plan = await self.plans.get(user_id, data.plan_id)
        if not plan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Subscription plan {data.plan_id} not found",
            )
        if data.end_date and data.end_date < data.start_date:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="end_date cannot be before start_date",
            )

        initial_status = (
            SubscriptionStatus.TRIALING.value
            if plan.trial_days > 0
            else SubscriptionStatus.ACTIVE.value
        )
        subscription = Subscription(
            user_id=user_id,
            customer_id=data.customer_id,
            plan_id=data.plan_id,
            status=initial_status,
            start_date=data.start_date,
            end_date=data.end_date,
            next_billing_date=self._next_billing(
                data.start_date, plan.billing_interval, plan.trial_days
            ),
            notes=data.notes,
        )
        return await self.repo.create(subscription)

    async def update(
        self, user_id: int, subscription_id: int, data: SubscriptionUpdate
    ) -> Subscription:
        sub = await self.get_or_404(user_id, subscription_id)
        if sub.status in (
            SubscriptionStatus.CANCELLED.value,
            SubscriptionStatus.EXPIRED.value,
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Cannot edit a {sub.status} subscription",
            )

        if data.plan_id is not None:
            if not await self.plans.get(user_id, data.plan_id):
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Subscription plan {data.plan_id} not found",
                )
            sub.plan_id = data.plan_id
        for field in ("end_date", "next_billing_date", "notes"):
            value = getattr(data, field)
            if value is not None:
                setattr(sub, field, value)
        return await self.repo.update(sub)

    async def change_status(
        self, user_id: int, subscription_id: int, new_status: SubscriptionStatus
    ) -> Subscription:
        sub = await self.get_or_404(user_id, subscription_id)
        current = sub.status
        target = new_status.value
        if target == current:
            return sub
        if target not in _SUB_TRANSITIONS.get(current, set()):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Cannot transition subscription from '{current}' to '{target}'",
            )
        sub.status = target
        if target == SubscriptionStatus.CANCELLED.value:
            sub.cancelled_at = date.today()
        return await self.repo.update(sub)

    async def delete(self, user_id: int, subscription_id: int) -> None:
        sub = await self.get_or_404(user_id, subscription_id)
        await self.repo.delete(sub)
