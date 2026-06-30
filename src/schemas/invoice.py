"""Invoice schemas."""
from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from src.models.invoice import InvoiceStatus
from src.schemas.customer import CustomerOut


# ---------- Invoice items ----------
class InvoiceItemBase(BaseModel):
    product_id: Optional[int] = None
    description: str = Field(min_length=1, max_length=512)
    quantity: int = Field(gt=0)
    unit_price: float = Field(ge=0)


class InvoiceItemCreate(InvoiceItemBase):
    pass


class InvoiceItemOut(InvoiceItemBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    total: float


# ---------- Payments (nested, read-only) ----------
class PaymentNested(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    amount: float
    payment_date: date
    method: str
    reference: Optional[str] = None


# ---------- Invoice ----------
class InvoiceBase(BaseModel):
    customer_id: int
    issue_date: date
    due_date: date
    tax_rate: float = Field(default=0.0, ge=0, le=100)
    discount: float = Field(default=0.0, ge=0)
    notes: Optional[str] = None


class InvoiceCreate(InvoiceBase):
    invoice_number: Optional[str] = Field(default=None, max_length=50)
    items: List[InvoiceItemCreate] = Field(min_length=1)


class InvoiceUpdate(BaseModel):
    customer_id: Optional[int] = None
    issue_date: Optional[date] = None
    due_date: Optional[date] = None
    tax_rate: Optional[float] = Field(default=None, ge=0, le=100)
    discount: Optional[float] = Field(default=None, ge=0)
    notes: Optional[str] = None
    items: Optional[List[InvoiceItemCreate]] = None


class InvoiceStatusUpdate(BaseModel):
    status: InvoiceStatus


class InvoiceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    invoice_number: str
    customer_id: int
    issue_date: date
    due_date: date
    status: str
    subtotal: float
    tax_rate: float
    tax_amount: float
    discount: float
    total: float
    notes: Optional[str] = None
    pdf_path: Optional[str] = None
    created_at: datetime


class InvoiceDetail(InvoiceOut):
    items: List[InvoiceItemOut] = []
    payments: List[PaymentNested] = []
    customer: Optional[CustomerOut] = None
    amount_paid: float = 0.0
    balance_due: float = 0.0
