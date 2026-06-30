"""Company profile endpoints."""
from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.core.security import get_current_user
from src.models.user import User
from src.schemas.company import CompanyOut, CompanyUpdate
from src.services.company import CompanyService

router = APIRouter(prefix="/company", tags=["Company"])


@router.get("/", response_model=CompanyOut)
async def get_company(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await CompanyService(db).get_or_404(current_user.id)


@router.put("/", response_model=CompanyOut)
async def update_company(
    data: CompanyUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create or update the company profile (upsert)."""
    return await CompanyService(db).upsert(current_user.id, data)


@router.post("/logo", response_model=CompanyOut)
async def upload_logo(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await CompanyService(db).upload_logo(current_user.id, file)
