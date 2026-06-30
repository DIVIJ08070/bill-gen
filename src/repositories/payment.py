"""Payment data access."""
from typing import List, Optional, Tuple

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.payment import Payment


class PaymentRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get(self, user_id: int, payment_id: int) -> Optional[Payment]:
        result = await self.db.execute(
            select(Payment).where(Payment.id == payment_id, Payment.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def list(
        self,
        user_id: int,
        skip: int = 0,
        limit: int = 20,
        invoice_id: Optional[int] = None,
        method: Optional[str] = None,
    ) -> Tuple[List[Payment], int]:
        conditions = [Payment.user_id == user_id]
        if invoice_id:
            conditions.append(Payment.invoice_id == invoice_id)
        if method:
            conditions.append(Payment.method == method)

        total = await self.db.scalar(
            select(func.count()).select_from(Payment).where(*conditions)
        )
        result = await self.db.execute(
            select(Payment)
            .where(*conditions)
            .order_by(Payment.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all()), int(total or 0)

    async def create(self, payment: Payment) -> Payment:
        self.db.add(payment)
        await self.db.flush()
        await self.db.refresh(payment)
        return payment

    async def delete(self, payment: Payment) -> None:
        await self.db.delete(payment)
        await self.db.flush()
