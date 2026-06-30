"""Payment schemas."""
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from src.models.payment import PaymentMethod


class PaymentBase(BaseModel):
    invoice_id: int
    amount: float = Field(gt=0)
    payment_date: date
    method: PaymentMethod = PaymentMethod.OTHER
    reference: Optional[str] = None
    notes: Optional[str] = None


class PaymentCreate(PaymentBase):
    pass


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    invoice_id: int
    amount: float
    payment_date: date
    method: str
    reference: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
