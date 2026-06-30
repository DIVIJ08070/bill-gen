"""Company profile data access."""
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.company import Company


class CompanyRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_user(self, user_id: int) -> Optional[Company]:
        result = await self.db.execute(
            select(Company).where(Company.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def create(self, company: Company) -> Company:
        self.db.add(company)
        await self.db.flush()
        await self.db.refresh(company)
        return company

    async def update(self, company: Company) -> Company:
        await self.db.flush()
        await self.db.refresh(company)
        return company
