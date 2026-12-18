from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from services.api.db import get_controller_by_email
from services.api.passwords import (
    hash_password,
    verify_password,
)
from services.shared.auth import create_access_token

router = APIRouter(prefix="/auth", tags=["Authentication"])

DUMMY_PASSWORD_HASH = hash_password(
    "not-a-real-controller-password"
)


class LoginRequest(BaseModel):
    email: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=256)


@router.post("/login")
def login(request: LoginRequest):
    user = get_controller_by_email(request.email)

    stored_hash = (
        user["password_hash"]
        if user is not None
        else DUMMY_PASSWORD_HASH
    )

    password_valid = verify_password(
        request.password,
        stored_hash,
    )

    if (
        user is None
        or not password_valid
        or not user["is_active"]
        or user["role"] != "controller"
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        user_id=user["id"],
        role=user["role"],
    )

    return {
        "access_token": access_token,
        "user": {
            "role": user["role"],
        },
    }
