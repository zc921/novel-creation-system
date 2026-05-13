from datetime import datetime, timezone
from typing import Annotated

from fastapi import Depends, HTTPException, Header, Query, status
from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.models.database import async_session_factory, get_db
from src.models.entities import User
from src.utils.helpers import generate_request_id
from src.utils.logger import get_logger

logger = get_logger(__name__)

ALGORITHM = "HS256"


def create_access_token(data: dict, expires_delta_minutes: int = 1440) -> str:
    from datetime import timedelta

    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=expires_delta_minutes)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.app_secret_key, algorithm=ALGORITHM)


async def get_current_user(
    authorization: Annotated[str | None, Header()] = None,
) -> User:
    # If no auth header, return a default admin user (skip login)
    if not authorization:
        return _make_default_user()

    token = authorization.replace("Bearer ", "") if authorization.startswith("Bearer ") else authorization

    try:
        payload = jwt.decode(token, settings.app_secret_key, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if not user_id:
            return _make_default_user()
    except JWTError:
        return _make_default_user()

    # Try to look up user in DB, fall back to default
    try:
        async with async_session_factory() as db:
            result = await db.execute(select(User).where(User.id == user_id))
            user = result.scalar_one_or_none()
            if not user or not user.is_active:
                return _make_default_user()
            return user
    except Exception:
        return _make_default_user()


def _make_default_user() -> User:
    """Create a default admin user object without DB access."""
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    user = User(
        id="00000000-0000-0000-0000-000000000001",
        username="admin",
        email="admin@novel-system.local",
        hashed_password="",
        is_active=True,
        role="admin",
    )
    user.created_at = now
    user.updated_at = now
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
DB = Annotated[AsyncSession, Depends(get_db)]


class PaginationParams:
    def __init__(
        self,
        page: int = Query(1, ge=1, description="页码"),
        page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    ):
        self.page = page
        self.page_size = page_size
        self.offset = (page - 1) * page_size


Pagination = Annotated[PaginationParams, Depends()]


def get_request_id() -> str:
    return generate_request_id()


def get_timestamp() -> datetime:
    return datetime.now(timezone.utc)
