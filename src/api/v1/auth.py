"""Auth endpoints."""
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.core.security import get_current_user
from src.models.user import User
from src.schemas.auth import (
    LoginRequest,
    TokenWithUser,
    UserCreate,
    UserOut,
    UserUpdate,
)
from src.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=TokenWithUser, status_code=status.HTTP_201_CREATED)
async def register(data: UserCreate, db: AsyncSession = Depends(get_db)):
    service = AuthService(db)
    user = await service.register(data)
    token, user = await service.login(data.email, data.password)
    return TokenWithUser(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenWithUser)
async def login(data: LoginRequest, db: AsyncSession = Depends(get_db)):
    """JSON login. Returns a JWT and the user profile."""
    service = AuthService(db)
    token, user = await service.login(data.email, data.password)
    return TokenWithUser(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.put("/me", response_model=UserOut)
async def update_me(
    data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = AuthService(db)
    return await service.update_profile(current_user, data)
