"""Subscription plan & subscription data access."""
from typing import List, Optional, Tuple

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.models.subscription import Subscription, SubscriptionPlan


class SubscriptionPlanRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get(self, user_id: int, plan_id: int) -> Optional[SubscriptionPlan]:
        result = await self.db.execute(
            select(SubscriptionPlan).where(
                SubscriptionPlan.id == plan_id, SubscriptionPlan.user_id == user_id
            )
        )
        return result.scalar_one_or_none()

    async def list(
        self,
        user_id: int,
        skip: int = 0,
        limit: int = 20,
        search: Optional[str] = None,
        is_active: Optional[bool] = None,
    ) -> Tuple[List[SubscriptionPlan], int]:
        conditions = [SubscriptionPlan.user_id == user_id]
        if search:
            term = f"%{search}%"
            conditions.append(
                or_(
                    SubscriptionPlan.name.ilike(term),
                    SubscriptionPlan.description.ilike(term),
                )
            )
        if is_active is not None:
            conditions.append(SubscriptionPlan.is_active == is_active)

        total = await self.db.scalar(
            select(func.count()).select_from(SubscriptionPlan).where(*conditions)
        )
        result = await self.db.execute(
            select(SubscriptionPlan)
            .where(*conditions)
            .order_by(SubscriptionPlan.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all()), int(total or 0)

    async def create(self, plan: SubscriptionPlan) -> SubscriptionPlan:
        self.db.add(plan)
        await self.db.flush()
        await self.db.refresh(plan)
        return plan

    async def update(self, plan: SubscriptionPlan) -> SubscriptionPlan:
        await self.db.flush()
        await self.db.refresh(plan)
        return plan

    async def delete(self, plan: SubscriptionPlan) -> None:
        await self.db.delete(plan)
        await self.db.flush()

    async def count_subscriptions(self, plan_id: int) -> int:
        total = await self.db.scalar(
            select(func.count())
            .select_from(Subscription)
            .where(Subscription.plan_id == plan_id)
        )
        return int(total or 0)


class SubscriptionRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get(self, user_id: int, subscription_id: int) -> Optional[Subscription]:
        result = await self.db.execute(
            select(Subscription)
            .where(
                Subscription.id == subscription_id, Subscription.user_id == user_id
            )
            .options(
                selectinload(Subscription.plan),
                selectinload(Subscription.customer),
            )
        )
        return result.scalar_one_or_none()

    async def list(
        self,
        user_id: int,
        skip: int = 0,
        limit: int = 20,
        status: Optional[str] = None,
        customer_id: Optional[int] = None,
        plan_id: Optional[int] = None,
    ) -> Tuple[List[Subscription], int]:
        conditions = [Subscription.user_id == user_id]
        if status:
            conditions.append(Subscription.status == status)
        if customer_id:
            conditions.append(Subscription.customer_id == customer_id)
        if plan_id:
            conditions.append(Subscription.plan_id == plan_id)

        total = await self.db.scalar(
            select(func.count()).select_from(Subscription).where(*conditions)
        )
        result = await self.db.execute(
            select(Subscription)
            .where(*conditions)
            .order_by(Subscription.created_at.desc())
            .offset(skip)
            .limit(limit)
            .options(
                selectinload(Subscription.plan),
                selectinload(Subscription.customer),
            )
        )
        return list(result.scalars().all()), int(total or 0)

    async def count_active(self, user_id: int) -> int:
        total = await self.db.scalar(
            select(func.count())
            .select_from(Subscription)
            .where(Subscription.user_id == user_id, Subscription.status == "active")
        )
        return int(total or 0)

    async def create(self, subscription: Subscription) -> Subscription:
        self.db.add(subscription)
        await self.db.flush()
        return await self.get(subscription.user_id, subscription.id)

    async def update(self, subscription: Subscription) -> Subscription:
        await self.db.flush()
        return await self.get(subscription.user_id, subscription.id)

    async def delete(self, subscription: Subscription) -> None:
        await self.db.delete(subscription)
        await self.db.flush()
