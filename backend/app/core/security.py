import asyncio
from datetime import datetime, timedelta, timezone
from uuid import UUID

import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_db
from app.models import User

ALGORITHM = "HS256"
RESET_TOKEN_MINUTES = 30
BCRYPT_MAX_BYTES = 72

bearer = HTTPBearer(auto_error=False)


def _unauthorized(message: str) -> HTTPException:
    return HTTPException(
        status_code=401,
        detail={"error": "unauthorized", "message": message},
        headers={"WWW-Authenticate": "Bearer"},
    )


# bcrypt is deliberately slow (that is the point), so it runs in a thread
# instead of blocking the event loop for every other request.
async def hash_password(password: str) -> str:
    hashed = await asyncio.to_thread(bcrypt.hashpw, password.encode(), bcrypt.gensalt())
    return hashed.decode()


async def verify_password(password: str, hashed: str) -> bool:
    encoded = password.encode()
    if len(encoded) > BCRYPT_MAX_BYTES:
        return False  # registration rejects these, so no stored hash can match
    return await asyncio.to_thread(bcrypt.checkpw, encoded, hashed.encode())


def create_access_token(user_id: UUID) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    return jwt.encode({"sub": str(user_id), "exp": expires}, settings.jwt_secret, algorithm=ALGORITHM)


def _reset_key(user: User) -> str:
    # Including the current password hash makes a link work only once: using it changes the
    # hash, so its signature no longer matches. It also means a reset token can never pass as
    # an access token, because the two are signed with different keys.
    return settings.jwt_secret + user.hashed_password


def create_reset_token(user: User) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=RESET_TOKEN_MINUTES)
    return jwt.encode({"sub": str(user.id), "exp": expires}, _reset_key(user), algorithm=ALGORITHM)


async def get_user_for_reset(token: str, db: AsyncSession) -> User | None:
    """The user a reset token belongs to, or None if it is invalid, expired or already used."""
    try:
        # The key depends on the user, so the id has to be read before the signature can be
        # checked. Nothing is trusted until the second decode succeeds.
        claimed_id = UUID(jwt.decode(token, options={"verify_signature": False})["sub"])
        # The row lock makes two simultaneous uses of one link wait for each other.
        user = await db.get(User, claimed_id, with_for_update=True)
        if user is None:
            return None
        jwt.decode(token, _reset_key(user), algorithms=[ALGORITHM], options={"require": ["exp", "sub"]})
        return user
    except (jwt.InvalidTokenError, KeyError, ValueError, TypeError, AttributeError):
        return None


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: AsyncSession = Depends(get_db),
) -> User:
    if credentials is None:
        raise _unauthorized("Missing bearer token.")
    try:
        # "require" rejects tokens that omit exp, which would otherwise never expire.
        payload = jwt.decode(
            credentials.credentials,
            settings.jwt_secret,
            algorithms=[ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
        user_id = UUID(payload["sub"])
    except jwt.ExpiredSignatureError:
        raise _unauthorized("Token has expired.")
    except (jwt.InvalidTokenError, ValueError):
        raise _unauthorized("Invalid token.")

    user = await db.get(User, user_id)
    if user is None:
        raise _unauthorized("Invalid token.")
    return user
