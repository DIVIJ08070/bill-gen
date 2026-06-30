"""Customer business logic."""
from typing import List, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.customer import Customer
from src.repositories.customer import CustomerRepository
from src.schemas.customer import CustomerCreate, CustomerUpdate


class CustomerService:
    def __init__(self, db: AsyncSession):
        self.repo = CustomerRepository(db)

    async def get_or_404(self, user_id: int, customer_id: int) -> Customer:
        customer = await self.repo.get(user_id, customer_id)
        if not customer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found"
            )
        return customer

    async def list(
        self, user_id: int, skip: int, limit: int, search: Optional[str]
    ) -> Tuple[List[Customer], int]:
        return await self.repo.list(user_id, skip, limit, search)

    async def create(self, user_id: int, data: CustomerCreate) -> Customer:
        customer = Customer(user_id=user_id, **data.model_dump())
        return await self.repo.create(customer)

    async def update(
        self, user_id: int, customer_id: int, data: CustomerUpdate
    ) -> Customer:
        customer = await self.get_or_404(user_id, customer_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(customer, field, value)
        return await self.repo.update(customer)

    async def delete(self, user_id: int, customer_id: int) -> None:
        customer = await self.get_or_404(user_id, customer_id)
        if await self.repo.invoice_count(customer_id) > 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot delete a customer that has invoices",
            )
        await self.repo.delete(customer)
