"""Invoice data access."""
from datetime import date
from typing import List, Optional, Tuple

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.models.invoice import Invoice


class InvoiceRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get(self, user_id: int, invoice_id: int) -> Optional[Invoice]:
        result = await self.db.execute(
            select(Invoice)
            .where(Invoice.id == invoice_id, Invoice.user_id == user_id)
            .options(
                selectinload(Invoice.items),
                selectinload(Invoice.payments),
                selectinload(Invoice.customer),
            )
            # Force a refresh of any identity-mapped instance so freshly added
            # items/payments are reflected (e.g. payment reconciliation).
            .execution_options(populate_existing=True)
        )
        return result.scalar_one_or_none()

    async def get_by_number(self, invoice_number: str) -> Optional[Invoice]:
        result = await self.db.execute(
            select(Invoice).where(Invoice.invoice_number == invoice_number)
        )
        return result.scalar_one_or_none()

    async def list(
        self,
        user_id: int,
        skip: int = 0,
        limit: int = 20,
        status: Optional[str] = None,
        customer_id: Optional[int] = None,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None,
    ) -> Tuple[List[Invoice], int]:
        conditions = [Invoice.user_id == user_id]
        if status:
            conditions.append(Invoice.status == status)
        if customer_id:
            conditions.append(Invoice.customer_id == customer_id)
        if date_from:
            conditions.append(Invoice.issue_date >= date_from)
        if date_to:
            conditions.append(Invoice.issue_date <= date_to)

        total = await self.db.scalar(
            select(func.count()).select_from(Invoice).where(*conditions)
        )
        result = await self.db.execute(
            select(Invoice)
            .where(*conditions)
            .order_by(Invoice.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all()), int(total or 0)

    async def count(self, user_id: int) -> int:
        total = await self.db.scalar(
            select(func.count()).select_from(Invoice).where(Invoice.user_id == user_id)
        )
        return int(total or 0)

    async def create(self, invoice: Invoice) -> Invoice:
        self.db.add(invoice)
        await self.db.flush()
        return await self.get(invoice.user_id, invoice.id)

    async def update(self, invoice: Invoice) -> Invoice:
        await self.db.flush()
        return await self.get(invoice.user_id, invoice.id)

    async def delete(self, invoice: Invoice) -> None:
        await self.db.delete(invoice)
        await self.db.flush()
