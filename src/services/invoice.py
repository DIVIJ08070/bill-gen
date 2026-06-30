"""Invoice business logic: totals, numbering, status flow, and PDF export."""
import os
from datetime import date, datetime, timezone
from typing import List, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import settings
from src.models.invoice import Invoice, InvoiceItem, InvoiceStatus
from src.repositories.company import CompanyRepository
from src.repositories.customer import CustomerRepository
from src.repositories.invoice import InvoiceRepository
from src.schemas.invoice import (
    InvoiceCreate,
    InvoiceItemCreate,
    InvoiceUpdate,
)
from src.utils.pdf_generator import generate_invoice_pdf

# Allowed status transitions.
_TRANSITIONS: dict[str, set[str]] = {
    InvoiceStatus.DRAFT.value: {InvoiceStatus.SENT.value, InvoiceStatus.CANCELLED.value},
    InvoiceStatus.SENT.value: {
        InvoiceStatus.PAID.value,
        InvoiceStatus.OVERDUE.value,
        InvoiceStatus.CANCELLED.value,
    },
    InvoiceStatus.OVERDUE.value: {
        InvoiceStatus.PAID.value,
        InvoiceStatus.CANCELLED.value,
    },
    InvoiceStatus.PAID.value: set(),
    InvoiceStatus.CANCELLED.value: set(),
}


class InvoiceService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = InvoiceRepository(db)
        self.customers = CustomerRepository(db)
        self.companies = CompanyRepository(db)

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _compute_items(items: List[InvoiceItemCreate]) -> List[InvoiceItem]:
        result = []
        for item in items:
            line_total = round(item.quantity * item.unit_price, 2)
            result.append(
                InvoiceItem(
                    product_id=item.product_id,
                    description=item.description,
                    quantity=item.quantity,
                    unit_price=item.unit_price,
                    total=line_total,
                )
            )
        return result

    @staticmethod
    def _apply_totals(invoice: Invoice, tax_rate: float, discount: float) -> None:
        subtotal = round(sum(i.total for i in invoice.items), 2)
        taxable = max(subtotal - discount, 0.0)
        tax_amount = round(taxable * tax_rate / 100.0, 2)
        invoice.subtotal = subtotal
        invoice.tax_rate = tax_rate
        invoice.discount = discount
        invoice.tax_amount = tax_amount
        invoice.total = round(taxable + tax_amount, 2)

    async def _generate_invoice_number(self, user_id: int) -> str:
        year = datetime.now(timezone.utc).year
        count = await self.repo.count(user_id)
        seq = count + 1
        # Ensure uniqueness even across concurrent/edited records.
        while True:
            candidate = f"INV-{year}-{seq:04d}"
            if await self.repo.get_by_number(candidate) is None:
                return candidate
            seq += 1

    async def _validate_customer(self, user_id: int, customer_id: int) -> None:
        customer = await self.customers.get(user_id, customer_id)
        if not customer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Customer {customer_id} not found",
            )

    # ------------------------------------------------------------------- public
    async def get_or_404(self, user_id: int, invoice_id: int) -> Invoice:
        invoice = await self.repo.get(user_id, invoice_id)
        if not invoice:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found"
            )
        return invoice

    async def list(
        self,
        user_id: int,
        skip: int,
        limit: int,
        status_filter: Optional[str],
        customer_id: Optional[int],
        date_from: Optional[date],
        date_to: Optional[date],
    ) -> Tuple[List[Invoice], int]:
        return await self.repo.list(
            user_id, skip, limit, status_filter, customer_id, date_from, date_to
        )

    async def create(self, user_id: int, data: InvoiceCreate) -> Invoice:
        await self._validate_customer(user_id, data.customer_id)

        if data.due_date < data.issue_date:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="due_date cannot be before issue_date",
            )

        number = data.invoice_number or await self._generate_invoice_number(user_id)
        if data.invoice_number and await self.repo.get_by_number(number):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Invoice number '{number}' already exists",
            )

        invoice = Invoice(
            user_id=user_id,
            customer_id=data.customer_id,
            invoice_number=number,
            issue_date=data.issue_date,
            due_date=data.due_date,
            status=InvoiceStatus.DRAFT.value,
            notes=data.notes,
        )
        invoice.items = self._compute_items(data.items)
        self._apply_totals(invoice, data.tax_rate, data.discount)
        return await self.repo.create(invoice)

    async def update(
        self, user_id: int, invoice_id: int, data: InvoiceUpdate
    ) -> Invoice:
        invoice = await self.get_or_404(user_id, invoice_id)
        if invoice.status in (InvoiceStatus.PAID.value, InvoiceStatus.CANCELLED.value):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Cannot edit a {invoice.status} invoice",
            )

        if data.customer_id is not None:
            await self._validate_customer(user_id, data.customer_id)
            invoice.customer_id = data.customer_id
        if data.issue_date is not None:
            invoice.issue_date = data.issue_date
        if data.due_date is not None:
            invoice.due_date = data.due_date
        if data.notes is not None:
            invoice.notes = data.notes

        if invoice.due_date < invoice.issue_date:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="due_date cannot be before issue_date",
            )

        if data.items is not None:
            if not data.items:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="An invoice must have at least one item",
                )
            invoice.items = self._compute_items(data.items)

        tax_rate = data.tax_rate if data.tax_rate is not None else invoice.tax_rate
        discount = data.discount if data.discount is not None else invoice.discount
        self._apply_totals(invoice, tax_rate, discount)

        # Totals changed → any cached PDF is stale.
        invoice.pdf_path = None
        return await self.repo.update(invoice)

    async def delete(self, user_id: int, invoice_id: int) -> None:
        invoice = await self.get_or_404(user_id, invoice_id)
        if invoice.status != InvoiceStatus.DRAFT.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only draft invoices can be deleted",
            )
        await self.repo.delete(invoice)

    async def change_status(
        self, user_id: int, invoice_id: int, new_status: InvoiceStatus
    ) -> Invoice:
        invoice = await self.get_or_404(user_id, invoice_id)
        current = invoice.status
        target = new_status.value
        if target == current:
            return invoice
        if target not in _TRANSITIONS.get(current, set()):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Cannot transition invoice from '{current}' to '{target}'",
            )
        invoice.status = target
        return await self.repo.update(invoice)

    async def sync_status_from_payments(self, invoice: Invoice) -> Invoice:
        """Auto-mark an invoice paid when its balance reaches zero."""
        if invoice.status in (
            InvoiceStatus.DRAFT.value,
            InvoiceStatus.CANCELLED.value,
            InvoiceStatus.PAID.value,
        ):
            return invoice
        if invoice.balance_due <= 0.0001 and invoice.total > 0:
            invoice.status = InvoiceStatus.PAID.value
            return await self.repo.update(invoice)
        return invoice

    async def generate_pdf(self, user_id: int, invoice_id: int) -> Tuple[str, str]:
        """Return (file_path, filename) for the invoice PDF, generating if needed."""
        invoice = await self.get_or_404(user_id, invoice_id)
        company = await self.companies.get_by_user(user_id)

        pdf_dir = os.path.join(settings.storage_dir, "invoices")
        filename = f"{invoice.invoice_number}.pdf"
        path = os.path.join(pdf_dir, filename)

        generate_invoice_pdf(invoice, invoice.customer, company, path)
        invoice.pdf_path = path
        await self.repo.update(invoice)
        return path, filename
