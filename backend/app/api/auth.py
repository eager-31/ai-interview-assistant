import hashlib

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_db
from app.core.errors import ApiError
from app.core.redis_client import get_redis
from app.core.security import (
    RESET_TOKEN_MINUTES,
    create_access_token,
    create_reset_token,
    get_user_for_reset,
    hash_password,
    verify_password,
)
from app.models import User
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserOut,
)
from app.services import email as email_service

router = APIRouter(prefix="/api/auth", tags=["auth"])

RESET_EMAIL_COOLDOWN_SECONDS = 60


@router.post("/register", response_model=UserOut, status_code=201)
async def register(body: RegisterRequest, db: AsyncSession = Depends(get_db)):
    user = User(
        email=body.email.lower(),
        hashed_password=await hash_password(body.password),
        first_name=body.first_name,
        last_name=body.last_name,
        target_role=body.target_role or None,
        experience_level=body.experience_level,
    )
    db.add(user)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail={"error": "email_taken", "message": "An account with this email already exists."})
    await db.refresh(user)
    return user


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    user = (await db.execute(select(User).where(User.email == body.email.lower()))).scalar_one_or_none()
    # Same error for an unknown email and a wrong password, so login can't be used to find out who has an account.
    if user is None or not await verify_password(body.password, user.hashed_password):
        raise HTTPException(
            status_code=401,
            detail={"error": "invalid_credentials", "message": "Incorrect email or password."},
            headers={"WWW-Authenticate": "Bearer"},
        )
    return TokenResponse(access_token=create_access_token(user.id))


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(
    body: ForgotPasswordRequest,
    request: Request,
    background: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    if not email_service.is_configured():
        raise ApiError(503, "email_not_configured", "Password reset emails are not set up on this server.")
    address = body.email.lower()
    user = (await db.execute(select(User).where(User.email == address))).scalar_one_or_none()
    # One email a minute per address, so this can't be used to flood someone's inbox.
    key = f"password-reset:{hashlib.sha256(address.encode()).hexdigest()}"
    allowed = await redis.set(key, 1, nx=True, ex=RESET_EMAIL_COOLDOWN_SECONDS)
    if user is not None and allowed:
        # After "#" the token stays in the browser: it is never sent to a server or written to access logs.
        link = f"{settings.frontend_url.rstrip('/')}/reset-password#token={create_reset_token(user)}"
        # Sent after the response, so the reply takes the same time whether or not the account exists.
        background.add_task(email_service.send_password_reset, request.app.state.http, user.email, link, RESET_TOKEN_MINUTES)
    return MessageResponse(message="If that email has an account, a reset link is on its way. It can take a minute to arrive.")


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(body: ResetPasswordRequest, db: AsyncSession = Depends(get_db)):
    user = await get_user_for_reset(body.token, db)
    if user is None:
        raise ApiError(400, "invalid_reset_token", "This reset link is invalid, expired or already used. Ask for a new one.")
    user.hashed_password = await hash_password(body.password)
    await db.commit()
    return MessageResponse(message="Your password has been changed.")
