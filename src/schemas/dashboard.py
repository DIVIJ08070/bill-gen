"""Dashboard analytics schemas."""
from typing import List

from pydantic import BaseModel

from src.schemas.invoice import InvoiceOut
from src.schemas.payment import PaymentOut


class DashboardSummary(BaseModel):
    total_revenue: float
    outstanding_amount: float
    overdue_amount: float
    total_invoices: int
    total_customers: int
    total_products: int
    active_subscriptions: int
    paid_invoices: int
    draft_invoices: int


class MonthlyRevenuePoint(BaseModel):
    month: str  # YYYY-MM
    revenue: float
    invoiced: float


class MonthlyRevenue(BaseModel):
    points: List[MonthlyRevenuePoint]


class RecentInvoices(BaseModel):
    items: List[InvoiceOut]


class RecentPayments(BaseModel):
    items: List[PaymentOut]
