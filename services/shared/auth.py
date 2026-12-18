import os
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

JWT_ALGORITHM = "HS256"
JWT_ISSUER = "civic-digital-twin"
JWT_AUDIENCE = "civic-controller"
JWT_EXPIRY_MINUTES = 60

bearer_scheme = HTTPBearer(auto_error=False)


def get_jwt_secret():
    secret = os.getenv("JWT_SECRET", "")

    if len(secret.encode("utf-8")) < 32:
        raise RuntimeError(
            "JWT_SECRET must contain at least 32 bytes"
        )

    return secret


def create_access_token(user_id: int, role: str):
    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user_id),
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=JWT_EXPIRY_MINUTES),
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE,
    }

    return jwt.encode(
        payload,
        get_jwt_secret(),
        algorithm=JWT_ALGORITHM,
    )


def unauthorized():
    return HTTPException(
        status_code=401,
        detail="Missing, invalid or expired access token",
        headers={"WWW-Authenticate": "Bearer"},
    )


def verify_access_token(token: str):
    try:
        payload = jwt.decode(
            token,
            get_jwt_secret(),
            algorithms=[JWT_ALGORITHM],
            issuer=JWT_ISSUER,
            audience=JWT_AUDIENCE,
            options={
                "require": [
                    "sub",
                    "role",
                    "iat",
                    "exp",
                    "iss",
                    "aud",
                ]
            },
        )

    except jwt.InvalidTokenError:
        raise unauthorized() from None

    if not payload["sub"].isdigit():
        raise unauthorized()

    if int(payload["sub"]) <= 0:
        raise unauthorized()

    if payload["role"] != "controller":
        raise HTTPException(
            status_code=403,
            detail="Controller permissions required",
        )

    return payload


def require_controller(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
):
    if credentials is None:
        raise unauthorized()

    if credentials.scheme.lower() != "bearer":
        raise unauthorized()

    return verify_access_token(credentials.credentials)
