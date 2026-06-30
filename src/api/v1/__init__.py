"""API v1 aggregate router."""
from fastapi import APIRouter

from src.api.v1 import (
    auth,
    company,
    customers,
    dashboard,
    invoices,
    payments,
    products,
    subscriptions,
)

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth.router)
api_router.include_router(company.router)
api_router.include_router(customers.router)
api_router.include_router(products.router)
api_router.include_router(invoices.router)
api_router.include_router(payments.router)
api_router.include_router(subscriptions.plans_router)
api_router.include_router(subscriptions.subs_router)
api_router.include_router(dashboard.router)
