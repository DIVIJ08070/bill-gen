"""Product business logic."""
from typing import List, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.product import Product
from src.repositories.product import ProductRepository
from src.schemas.product import ProductCreate, ProductUpdate


class ProductService:
    def __init__(self, db: AsyncSession):
        self.repo = ProductRepository(db)

    async def get_or_404(self, user_id: int, product_id: int) -> Product:
        product = await self.repo.get(user_id, product_id)
        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Product not found"
            )
        return product

    async def list(
        self,
        user_id: int,
        skip: int,
        limit: int,
        search: Optional[str],
        is_active: Optional[bool],
    ) -> Tuple[List[Product], int]:
        return await self.repo.list(user_id, skip, limit, search, is_active)

    async def create(self, user_id: int, data: ProductCreate) -> Product:
        product = Product(user_id=user_id, **data.model_dump())
        return await self.repo.create(product)

    async def update(
        self, user_id: int, product_id: int, data: ProductUpdate
    ) -> Product:
        product = await self.get_or_404(user_id, product_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(product, field, value)
        return await self.repo.update(product)

    async def delete(self, user_id: int, product_id: int) -> None:
        product = await self.get_or_404(user_id, product_id)
        await self.repo.delete(product)
