"""Dashboard analytics endpoints."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.core.security import get_current_user
from src.models.user import User
from src.schemas.dashboard import (
    DashboardSummary,
    MonthlyRevenue,
    RecentInvoices,
    RecentPayments,
)
from src.services.dashboard import DashboardService

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummary)
async def get_summary(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await DashboardService(db).summary(current_user.id)


@router.get("/recent-invoices", response_model=RecentInvoices)
async def get_recent_invoices(
    limit: int = Query(5, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    items = await DashboardService(db).recent_invoices(current_user.id, limit)
    return RecentInvoices(items=items)


@router.get("/recent-payments", response_model=RecentPayments)
async def get_recent_payments(
    limit: int = Query(5, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    items = await DashboardService(db).recent_payments(current_user.id, limit)
    return RecentPayments(items=items)


@router.get("/monthly-revenue", response_model=MonthlyRevenue)
async def get_monthly_revenue(
    months: int = Query(12, ge=1, le=36),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await DashboardService(db).monthly_revenue(current_user.id, months)
