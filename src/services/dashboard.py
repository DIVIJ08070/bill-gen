"""Dashboard analytics aggregation."""
from collections import OrderedDict
from datetime import date, datetime, timezone
from typing import List

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.customer import Customer
from src.models.invoice import Invoice, InvoiceStatus
from src.models.payment import Payment
from src.models.product import Product
from src.models.subscription import Subscription, SubscriptionStatus
from src.schemas.dashboard import (
    DashboardSummary,
    MonthlyRevenue,
    MonthlyRevenuePoint,
)


class DashboardService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def summary(self, user_id: int) -> DashboardSummary:
        # Total revenue = all payments collected.
        total_revenue = await self.db.scalar(
            select(func.coalesce(func.sum(Payment.amount), 0.0)).where(
                Payment.user_id == user_id
            )
        )

        # Per-invoice paid amounts (for outstanding / overdue computation).
        paid_subq = (
            select(
                Payment.invoice_id.label("invoice_id"),
                func.coalesce(func.sum(Payment.amount), 0.0).label("paid"),
            )
            .where(Payment.user_id == user_id)
            .group_by(Payment.invoice_id)
            .subquery()
        )

        open_statuses = (InvoiceStatus.SENT.value, InvoiceStatus.OVERDUE.value)

        outstanding = await self.db.scalar(
            select(
                func.coalesce(
                    func.sum(Invoice.total - func.coalesce(paid_subq.c.paid, 0.0)), 0.0
                )
            )
            .select_from(Invoice)
            .outerjoin(paid_subq, paid_subq.c.invoice_id == Invoice.id)
            .where(Invoice.user_id == user_id, Invoice.status.in_(open_statuses))
        )

        today = date.today()
        overdue = await self.db.scalar(
            select(
                func.coalesce(
                    func.sum(Invoice.total - func.coalesce(paid_subq.c.paid, 0.0)), 0.0
                )
            )
            .select_from(Invoice)
            .outerjoin(paid_subq, paid_subq.c.invoice_id == Invoice.id)
            .where(
                Invoice.user_id == user_id,
                Invoice.status.in_(open_statuses),
                Invoice.due_date < today,
            )
        )

        total_invoices = await self._count(Invoice, user_id)
        total_customers = await self._count(Customer, user_id)
        total_products = await self._count(Product, user_id)

        active_subscriptions = await self.db.scalar(
            select(func.count())
            .select_from(Subscription)
            .where(
                Subscription.user_id == user_id,
                Subscription.status.in_(
                    (SubscriptionStatus.ACTIVE.value, SubscriptionStatus.TRIALING.value)
                ),
            )
        )

        paid_invoices = await self.db.scalar(
            select(func.count())
            .select_from(Invoice)
            .where(Invoice.user_id == user_id, Invoice.status == InvoiceStatus.PAID.value)
        )
        draft_invoices = await self.db.scalar(
            select(func.count())
            .select_from(Invoice)
            .where(Invoice.user_id == user_id, Invoice.status == InvoiceStatus.DRAFT.value)
        )

        return DashboardSummary(
            total_revenue=round(float(total_revenue or 0.0), 2),
            outstanding_amount=round(float(outstanding or 0.0), 2),
            overdue_amount=round(float(overdue or 0.0), 2),
            total_invoices=int(total_invoices or 0),
            total_customers=int(total_customers or 0),
            total_products=int(total_products or 0),
            active_subscriptions=int(active_subscriptions or 0),
            paid_invoices=int(paid_invoices or 0),
            draft_invoices=int(draft_invoices or 0),
        )

    async def recent_invoices(self, user_id: int, limit: int = 5) -> List[Invoice]:
        result = await self.db.execute(
            select(Invoice)
            .where(Invoice.user_id == user_id)
            .order_by(Invoice.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def recent_payments(self, user_id: int, limit: int = 5) -> List[Payment]:
        result = await self.db.execute(
            select(Payment)
            .where(Payment.user_id == user_id)
            .order_by(Payment.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def monthly_revenue(self, user_id: int, months: int = 12) -> MonthlyRevenue:
        # Build the last `months` buckets (oldest → newest), seeded to zero.
        today = date.today()
        buckets: "OrderedDict[str, MonthlyRevenuePoint]" = OrderedDict()
        year, month = today.year, today.month
        keys: List[str] = []
        for _ in range(months):
            keys.append(f"{year:04d}-{month:02d}")
            month -= 1
            if month == 0:
                month = 12
                year -= 1
        for key in reversed(keys):
            buckets[key] = MonthlyRevenuePoint(month=key, revenue=0.0, invoiced=0.0)

        oldest_key = next(iter(buckets))
        oldest_year, oldest_month = (int(p) for p in oldest_key.split("-"))
        start = date(oldest_year, oldest_month, 1)

        # Revenue collected per month (by payment_date).
        pay_rows = await self.db.execute(
            select(Payment.payment_date, Payment.amount).where(
                Payment.user_id == user_id, Payment.payment_date >= start
            )
        )
        for pay_date, amount in pay_rows:
            key = f"{pay_date.year:04d}-{pay_date.month:02d}"
            if key in buckets:
                buckets[key].revenue = round(buckets[key].revenue + float(amount), 2)

        # Amount invoiced per month (by issue_date).
        inv_rows = await self.db.execute(
            select(Invoice.issue_date, Invoice.total).where(
                Invoice.user_id == user_id,
                Invoice.issue_date >= start,
                Invoice.status != InvoiceStatus.CANCELLED.value,
            )
        )
        for issue_date, total in inv_rows:
            key = f"{issue_date.year:04d}-{issue_date.month:02d}"
            if key in buckets:
                buckets[key].invoiced = round(buckets[key].invoiced + float(total), 2)

        return MonthlyRevenue(points=list(buckets.values()))

    async def _count(self, model, user_id: int) -> int:
        total = await self.db.scalar(
            select(func.count()).select_from(model).where(model.user_id == user_id)
        )
        return int(total or 0)
