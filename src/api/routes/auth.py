from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, HTTPException, status
from passlib.context import CryptContext
from sqlalchemy import select

from src.api.deps import CurrentUser, DB, create_access_token
from src.models.entities import User
from src.models.schemas import BaseResponse, UserCreate, UserLogin, UserUpdate

router = APIRouter(prefix="/auth", tags=["认证"])
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


@router.post("/register", response_model=BaseResponse)
async def register(data: UserCreate, db: DB):
    existing = await db.execute(select(User).where((User.username == data.username) | (User.email == data.email)))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="用户名或邮箱已存在")

    user = User(
        id=str(uuid4()),
        username=data.username,
        email=data.email,
        hashed_password=pwd_context.hash(data.password),
    )
    db.add(user)
    await db.flush()

    token = create_access_token({"sub": user.id})
    return BaseResponse(
        code=200,
        message="注册成功",
        data={"access_token": token, "token_type": "bearer", "user_id": user.id},
        timestamp=datetime.now(timezone.utc),
    )


@router.post("/login", response_model=BaseResponse)
async def login(data: UserLogin, db: DB):
    result = await db.execute(select(User).where(User.username == data.username))
    user = result.scalar_one_or_none()

    if not user or not pwd_context.verify(data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="账号已被禁用")

    token = create_access_token({"sub": user.id})
    return BaseResponse(
        code=200,
        message="登录成功",
        data={"access_token": token, "token_type": "bearer", "user_id": user.id},
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/me", response_model=BaseResponse)
async def get_profile(user: CurrentUser):
    return BaseResponse(
        code=200, message="success",
        data={
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": user.role,
            "is_active": user.is_active,
            "created_at": user.created_at.isoformat(),
        },
        timestamp=datetime.now(timezone.utc),
    )


@router.put("/me", response_model=BaseResponse)
async def update_profile(data: UserUpdate, user: CurrentUser, db: DB):
    if data.email:
        existing = await db.execute(select(User).where(User.email == data.email, User.id != user.id))
        if existing.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="邮箱已被使用")
        user.email = data.email

    if data.password:
        user.hashed_password = pwd_context.hash(data.password)

    await db.flush()
    return BaseResponse(code=200, message="资料更新成功", timestamp=datetime.now(timezone.utc))
