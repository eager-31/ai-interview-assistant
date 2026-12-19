from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator

from app.core.security import BCRYPT_MAX_BYTES


Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
ExperienceLevel = Literal["student", "fresher", "experienced"]


class NewPassword(BaseModel):
    password: str = Field(min_length=8, max_length=BCRYPT_MAX_BYTES)

    @field_validator("password")
    @classmethod
    def fits_bcrypt(cls, value: str) -> str:
        if len(value.encode()) > BCRYPT_MAX_BYTES:
            raise ValueError(f"Password must be at most {BCRYPT_MAX_BYTES} bytes.")
        return value


class RegisterRequest(NewPassword):
    email: EmailStr
    first_name: Name
    last_name: Name
    target_role: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] | None = None
    experience_level: ExperienceLevel | None = None


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(NewPassword):
    token: str = Field(max_length=2048)


class MessageResponse(BaseModel):
    message: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    first_name: str | None
    last_name: str | None
    target_role: str | None
    experience_level: ExperienceLevel | None
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
