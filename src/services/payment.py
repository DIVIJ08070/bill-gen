"""Payment business logic with invoice auto-reconciliation."""
from typing import List, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.invoice import InvoiceStatus
from src.models.payment import Payment
from src.repositories.invoice import InvoiceRepository
from src.repositories.payment import PaymentRepository
from src.schemas.payment import PaymentCreate
from src.services.invoice import InvoiceService


class PaymentService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = PaymentRepository(db)
        self.invoices = InvoiceRepository(db)
        self.invoice_service = InvoiceService(db)

    async def get_or_404(self, user_id: int, payment_id: int) -> Payment:
        payment = await self.repo.get(user_id, payment_id)
        if not payment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Payment not found"
            )
        return payment

    async def list(
        self,
        user_id: int,
        skip: int,
        limit: int,
        invoice_id: Optional[int],
        method: Optional[str],
    ) -> Tuple[List[Payment], int]:
        return await self.repo.list(user_id, skip, limit, invoice_id, method)

    async def create(self, user_id: int, data: PaymentCreate) -> Payment:
        invoice = await self.invoices.get(user_id, data.invoice_id)
        if not invoice:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Invoice {data.invoice_id} not found",
            )
        if invoice.status in (
            InvoiceStatus.DRAFT.value,
            InvoiceStatus.CANCELLED.value,
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Cannot record a payment against a {invoice.status} invoice",
            )

        balance = invoice.balance_due
        if data.amount > balance + 0.01:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Payment ({data.amount}) exceeds outstanding balance ({balance})",
            )

        payment = Payment(
            user_id=user_id,
            invoice_id=data.invoice_id,
            amount=data.amount,
            payment_date=data.payment_date,
            method=data.method.value,
            reference=data.reference,
            notes=data.notes,
        )
        payment = await self.repo.create(payment)

        # Reconcile invoice status against the new balance.
        refreshed = await self.invoices.get(user_id, data.invoice_id)
        await self.invoice_service.sync_status_from_payments(refreshed)
        return payment

    async def delete(self, user_id: int, payment_id: int) -> None:
        payment = await self.get_or_404(user_id, payment_id)
        invoice_id = payment.invoice_id
        await self.repo.delete(payment)

        # Re-open a previously-paid invoice if it now has an outstanding balance.
        invoice = await self.invoices.get(user_id, invoice_id)
        if (
            invoice
            and invoice.status == InvoiceStatus.PAID.value
            and invoice.balance_due > 0.0001
        ):
            invoice.status = InvoiceStatus.SENT.value
            await self.invoices.update(invoice)
