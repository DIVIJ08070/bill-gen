"""Company profile business logic, including logo upload."""
import os
import uuid

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import settings
from src.models.company import Company
from src.repositories.company import CompanyRepository
from src.schemas.company import CompanyUpdate

ALLOWED_LOGO_TYPES = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/gif": ".gif",
    "image/webp": ".webp",
}
MAX_LOGO_BYTES = 5 * 1024 * 1024  # 5 MB


class CompanyService:
    def __init__(self, db: AsyncSession):
        self.repo = CompanyRepository(db)

    async def get_or_404(self, user_id: int) -> Company:
        company = await self.repo.get_by_user(user_id)
        if not company:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Company profile not found. Create it with PUT /company.",
            )
        return company

    async def get(self, user_id: int) -> Company | None:
        return await self.repo.get_by_user(user_id)

    async def upsert(self, user_id: int, data: CompanyUpdate) -> Company:
        company = await self.repo.get_by_user(user_id)
        if company is None:
            if not data.name:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="`name` is required to create a company profile",
                )
            company = Company(user_id=user_id, **data.model_dump(exclude_unset=True))
            return await self.repo.create(company)

        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(company, field, value)
        return await self.repo.update(company)

    async def upload_logo(self, user_id: int, file: UploadFile) -> Company:
        company = await self.get_or_404(user_id)

        if file.content_type not in ALLOWED_LOGO_TYPES:
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail=f"Unsupported image type: {file.content_type}",
            )

        contents = await file.read()
        if len(contents) > MAX_LOGO_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="Logo file too large (max 5 MB)",
            )

        logo_dir = os.path.join(settings.storage_dir, "logos")
        os.makedirs(logo_dir, exist_ok=True)
        ext = ALLOWED_LOGO_TYPES[file.content_type]
        filename = f"logo_{user_id}_{uuid.uuid4().hex[:8]}{ext}"
        path = os.path.join(logo_dir, filename)

        # Remove an existing logo if present.
        if company.logo_path and os.path.exists(company.logo_path):
            try:
                os.remove(company.logo_path)
            except OSError:
                pass

        with open(path, "wb") as f:
            f.write(contents)

        company.logo_path = path
        return await self.repo.update(company)
