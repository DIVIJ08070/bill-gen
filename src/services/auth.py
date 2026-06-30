"""Authentication & user-profile business logic."""
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from src.models.user import User
from src.repositories.user import UserRepository
from src.schemas.auth import UserCreate, UserUpdate


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = UserRepository(db)

    async def register(self, data: UserCreate) -> User:
        existing = await self.repo.get_by_email(data.email)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A user with this email already exists",
            )
        user = User(
            email=data.email,
            full_name=data.full_name,
            hashed_password=hash_password(data.password),
        )
        return await self.repo.create(user)

    async def authenticate(self, email: str, password: str) -> User:
        user = await self.repo.get_by_email(email)
        if not user or not verify_password(password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Inactive user"
            )
        return user

    async def login(self, email: str, password: str) -> tuple[str, User]:
        user = await self.authenticate(email, password)
        token = create_access_token(user.id)
        return token, user

    async def update_profile(self, user: User, data: UserUpdate) -> User:
        if data.email and data.email != user.email:
            existing = await self.repo.get_by_email(data.email)
            if existing and existing.id != user.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="A user with this email already exists",
                )
            user.email = data.email
        if data.full_name is not None:
            user.full_name = data.full_name
        if data.password:
            user.hashed_password = hash_password(data.password)
        return await self.repo.update(user)
