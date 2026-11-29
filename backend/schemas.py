from datetime import datetime
from typing import Any

from email_validator import EmailNotValidError, validate_email
from pydantic import BaseModel, ConfigDict, Field, field_validator


def normalize_and_validate_email(value: Any) -> str:
    if not isinstance(value, str):
        raise ValueError("Email must be a string")

    normalized = value.strip().lower()
    if len(normalized) > 254:
        raise ValueError("Email must be at most 254 characters")

    try:
        result = validate_email(normalized, check_deliverability=False)
    except EmailNotValidError as exc:
        raise ValueError("Enter a valid email address") from exc
    return result.normalized.lower()


class RegisterRequest(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=128)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: Any) -> str:
        return normalize_and_validate_email(value)

    @field_validator("password")
    @classmethod
    def validate_registration_password(cls, value: str) -> str:
        if len(value) < 8:
            raise ValueError("Password must be at least 8 characters")
        if not any(character.isalpha() for character in value):
            raise ValueError("Password must contain at least one letter")
        if not any(character.isdigit() for character in value):
            raise ValueError("Password must contain at least one number")
        return value


class LoginRequest(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=128)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: Any) -> str:
        return normalize_and_validate_email(value)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    email: str
    created_at: datetime = Field(alias="createdAt")


class UserSummary(BaseModel):
    id: str
    email: str


class LoginResponse(BaseModel):
    token: str
    expires_in: int = Field(alias="expiresIn")
    user: UserSummary
