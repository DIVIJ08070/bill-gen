"""Subscription plan & subscription schemas."""
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from src.models.subscription import BillingInterval, SubscriptionStatus
from src.schemas.customer import CustomerOut


# ---------- Subscription Plan ----------
class SubscriptionPlanBase(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    price: float = Field(ge=0)
    currency: str = Field(default="USD", max_length=10)
    billing_interval: BillingInterval = BillingInterval.MONTHLY
    trial_days: int = Field(default=0, ge=0)
    features: Optional[str] = None
    is_active: bool = True


class SubscriptionPlanCreate(SubscriptionPlanBase):
    pass


class SubscriptionPlanUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = None
    price: Optional[float] = Field(default=None, ge=0)
    currency: Optional[str] = Field(default=None, max_length=10)
    billing_interval: Optional[BillingInterval] = None
    trial_days: Optional[int] = Field(default=None, ge=0)
    features: Optional[str] = None
    is_active: Optional[bool] = None


class SubscriptionPlanOut(SubscriptionPlanBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


# ---------- Subscription ----------
class SubscriptionBase(BaseModel):
    customer_id: int
    plan_id: int
    start_date: date
    end_date: Optional[date] = None
    notes: Optional[str] = None


class SubscriptionCreate(SubscriptionBase):
    pass


class SubscriptionUpdate(BaseModel):
    plan_id: Optional[int] = None
    end_date: Optional[date] = None
    next_billing_date: Optional[date] = None
    notes: Optional[str] = None


class SubscriptionStatusUpdate(BaseModel):
    status: SubscriptionStatus


class SubscriptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_id: int
    plan_id: int
    status: str
    start_date: date
    end_date: Optional[date] = None
    next_billing_date: Optional[date] = None
    cancelled_at: Optional[date] = None
    notes: Optional[str] = None
    created_at: datetime


class SubscriptionDetail(SubscriptionOut):
    plan: Optional[SubscriptionPlanOut] = None
    customer: Optional[CustomerOut] = None
