"""Product data access."""
from typing import List, Optional, Tuple

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.product import Product


class ProductRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get(self, user_id: int, product_id: int) -> Optional[Product]:
        result = await self.db.execute(
            select(Product).where(Product.id == product_id, Product.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def list(
        self,
        user_id: int,
        skip: int = 0,
        limit: int = 20,
        search: Optional[str] = None,
        is_active: Optional[bool] = None,
    ) -> Tuple[List[Product], int]:
        conditions = [Product.user_id == user_id]
        if search:
            term = f"%{search}%"
            conditions.append(
                or_(Product.name.ilike(term), Product.description.ilike(term))
            )
        if is_active is not None:
            conditions.append(Product.is_active == is_active)

        total = await self.db.scalar(
            select(func.count()).select_from(Product).where(*conditions)
        )
        result = await self.db.execute(
            select(Product)
            .where(*conditions)
            .order_by(Product.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all()), int(total or 0)

    async def create(self, product: Product) -> Product:
        self.db.add(product)
        await self.db.flush()
        await self.db.refresh(product)
        return product

    async def update(self, product: Product) -> Product:
        await self.db.flush()
        await self.db.refresh(product)
        return product

    async def delete(self, product: Product) -> None:
        await self.db.delete(product)
        await self.db.flush()
