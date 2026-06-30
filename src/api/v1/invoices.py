"""Invoice endpoints."""
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import Pagination, paginated_response, pagination_params
from src.core.database import get_db
from src.core.security import get_current_user
from src.models.invoice import InvoiceStatus
from src.models.user import User
from src.schemas.common import Paginated
from src.schemas.invoice import (
    InvoiceCreate,
    InvoiceDetail,
    InvoiceOut,
    InvoiceStatusUpdate,
    InvoiceUpdate,
)
from src.services.invoice import InvoiceService

router = APIRouter(prefix="/invoices", tags=["Invoices"])


@router.get("/", response_model=Paginated[InvoiceOut])
async def list_invoices(
    status_filter: Optional[InvoiceStatus] = Query(None, alias="status"),
    customer_id: Optional[int] = Query(None),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    pagination: Pagination = Depends(pagination_params),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    items, total = await InvoiceService(db).list(
        current_user.id,
        pagination.skip,
        pagination.limit,
        status_filter.value if status_filter else None,
        customer_id,
        date_from,
        date_to,
    )
    return paginated_response(items, total, pagination)


@router.post("/", response_model=InvoiceDetail, status_code=status.HTTP_201_CREATED)
async def create_invoice(
    data: InvoiceCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await InvoiceService(db).create(current_user.id, data)


@router.get("/{invoice_id}", response_model=InvoiceDetail)
async def get_invoice(
    invoice_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await InvoiceService(db).get_or_404(current_user.id, invoice_id)


@router.put("/{invoice_id}", response_model=InvoiceDetail)
async def update_invoice(
    invoice_id: int,
    data: InvoiceUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await InvoiceService(db).update(current_user.id, invoice_id, data)


@router.delete("/{invoice_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_invoice(
    invoice_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await InvoiceService(db).delete(current_user.id, invoice_id)


@router.patch("/{invoice_id}/status", response_model=InvoiceDetail)
async def change_invoice_status(
    invoice_id: int,
    data: InvoiceStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await InvoiceService(db).change_status(
        current_user.id, invoice_id, data.status
    )


@router.get("/{invoice_id}/pdf")
async def download_invoice_pdf(
    invoice_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    path, filename = await InvoiceService(db).generate_pdf(current_user.id, invoice_id)
    return FileResponse(path, media_type="application/pdf", filename=filename)
