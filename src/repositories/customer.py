"""Customer data access."""
from typing import List, Optional, Tuple

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.customer import Customer
from src.models.invoice import Invoice


class CustomerRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get(self, user_id: int, customer_id: int) -> Optional[Customer]:
        result = await self.db.execute(
            select(Customer).where(
                Customer.id == customer_id, Customer.user_id == user_id
            )
        )
        return result.scalar_one_or_none()

    async def list(
        self,
        user_id: int,
        skip: int = 0,
        limit: int = 20,
        search: Optional[str] = None,
    ) -> Tuple[List[Customer], int]:
        conditions = [Customer.user_id == user_id]
        if search:
            term = f"%{search}%"
            conditions.append(
                or_(
                    Customer.name.ilike(term),
                    Customer.email.ilike(term),
                    Customer.phone.ilike(term),
                )
            )

        total = await self.db.scalar(
            select(func.count()).select_from(Customer).where(*conditions)
        )
        result = await self.db.execute(
            select(Customer)
            .where(*conditions)
            .order_by(Customer.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all()), int(total or 0)

    async def create(self, customer: Customer) -> Customer:
        self.db.add(customer)
        await self.db.flush()
        await self.db.refresh(customer)
        return customer

    async def update(self, customer: Customer) -> Customer:
        await self.db.flush()
        await self.db.refresh(customer)
        return customer

    async def delete(self, customer: Customer) -> None:
        await self.db.delete(customer)
        await self.db.flush()

    async def invoice_count(self, customer_id: int) -> int:
        total = await self.db.scalar(
            select(func.count())
            .select_from(Invoice)
            .where(Invoice.customer_id == customer_id)
        )
        return int(total or 0)
