import os
from pathlib import Path

import jwt
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Civic Digital Twin - Agent API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# URLs of the other backend services
MAIN_API_URL = os.getenv(
    "MAIN_API_URL",
    "http://127.0.0.1:8000"
)

FORECAST_API_URL = os.getenv(
    "FORECAST_API_URL",
    "http://127.0.0.1:8002"
)

REQUEST_TIMEOUT = 15.0

# JWT configuration — must match the Main API
JWT_ALGORITHM = "HS256"
JWT_ISSUER = "civic-digital-twin"
JWT_AUDIENCE = "civic-controller"

bearer_scheme = HTTPBearer(auto_error=False)


def get_jwt_secret():
    secret = os.getenv("JWT_SECRET", "")

    if len(secret.encode("utf-8")) < 32:
        raise RuntimeError(
            "JWT_SECRET must contain at least 32 bytes"
        )

    return secret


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

    if not payload["sub"].isdigit() or int(payload["sub"]) <= 0:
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

def get_auth_headers(token: str):
    return {
        "Authorization": f"Bearer {token}"
    }

async def fetch_unresolved_reports(token: str):
    import httpx

    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
            response = await client.get(
                f"{MAIN_API_URL}/reports",
                params={"resolved": "false"},
                headers=get_auth_headers(token),
            )

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="Main API request timed out",
        ) from None

    except httpx.RequestError:
        raise HTTPException(
            status_code=503,
            detail="Main API is unavailable",
        ) from None

    if response.status_code in (401, 403):
        raise HTTPException(
            status_code=response.status_code,
            detail="Main API authentication failed",
        )

    if response.status_code >= 400:
        raise HTTPException(
            status_code=502,
            detail="Main API returned an error",
        )

    return response.json()

async def fetch_ward_forecast(token: str, ward_id: int):
    import httpx

    try:
        async with httpx.AsyncClient(
            timeout=REQUEST_TIMEOUT
        ) as client:
            response = await client.get(
                f"{FORECAST_API_URL}/forecast",
                params={
                    "ward_id": ward_id,
                    "hours": 48,
                    "metric": "aqi",
                },
                headers=get_auth_headers(token),
            )

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="Forecast API request timed out",
        ) from None

    except httpx.RequestError:
        raise HTTPException(
            status_code=503,
            detail="Forecast API is unavailable",
        ) from None

    if response.status_code == 503:
        return None

    if response.status_code in (401, 403):
        raise HTTPException(
            status_code=response.status_code,
            detail="Forecast API authentication failed",
        )

    if response.status_code >= 400:
        raise HTTPException(
            status_code=502,
            detail="Forecast API returned an error",
        )

    return response.json()

def group_reports(reports: list):
    grouped = {}

    for report in reports:
        key = (report["ward_id"], report["issue_class"])

        if key not in grouped:
            grouped[key] = {
                "ward_id": report["ward_id"],
                "issue": report["issue_class"],
                "severity": report["severity"],
                "total_reports": 0,
                "locations": 0,
            }

        grouped[key]["total_reports"] += report["report_count"]
        grouped[key]["locations"] += 1

        severity_order = {
            "low": 1,
            "medium": 2,
            "high": 3,
        }

        if severity_order.get(report["severity"], 0) > severity_order.get(
            grouped[key]["severity"], 0
        ):
            grouped[key]["severity"] = report["severity"]

    return list(grouped.values())

def calculate_aqi_boost(peak_aqi):
    if peak_aqi is None:
        return 0

    if peak_aqi > 400:
        return 1.5
    elif peak_aqi > 300:
        return 1.0
    elif peak_aqi > 200:
        return 0.5

    return 0


def calculate_priority_score(group: dict, peak_aqi=None):
    severity_scores = {
        "low": 1,
        "medium": 2,
        "high": 3,
    }

    severity_score = severity_scores.get(group["severity"], 0)
    report_score = min(group["total_reports"], 10) // 2
    aqi_boost = calculate_aqi_boost(peak_aqi)

    return severity_score + report_score + aqi_boost

def get_recommended_action(issue: str):
    actions = {
        "pothole": "Dispatch PWD road maintenance team",
        "garbage": "Dispatch municipal sanitation team",
        "waterlogging": "Dispatch drainage response team",
    }

    return actions.get(
        issue.lower(),
        "Assign the issue to the appropriate municipal department",
    )

def create_action_plan(grouped_reports: list, forecasts: dict):
    plan = []

    for group in grouped_reports:
        ward_id = group["ward_id"]
        issue = group["issue"]

        forecast = forecasts.get(ward_id)

        if forecast:
            peak_aqi = max(
                (item["value"] for item in forecast),
                default=None,
            )
        else:
            peak_aqi = None

        justification = (
            f'{group["severity"].capitalize()} severity, '
            f'{group["total_reports"]} corroborating reports '
            f'across {group["locations"]} report records'
        )

        if peak_aqi is not None:
            justification += f", forecast peak AQI: {peak_aqi}"
        else:
            justification += ", AQI forecast unavailable"

        plan.append({
            "ward": f"Ward {ward_id}",
            "issue": issue,
            "priority": calculate_priority_score(group, peak_aqi),
            "action": get_recommended_action(issue),
            "justification": justification,
        })

    plan.sort(key=lambda item: item["priority"], reverse=True)

    for index, item in enumerate(plan, start=1):
        item["priority"] = index

    return plan

@app.get("/")
def home():
    return {
        "message": "Civic Digital Twin Agent API is running"
    }

@app.post("/agent/plan")
async def generate_plan(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
):
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise unauthorized()

    token = credentials.credentials

    verify_access_token(token)

    reports = await fetch_unresolved_reports(token)

    if not reports:
        return []

    grouped_reports = group_reports(reports)

    ward_ids = sorted({
        group["ward_id"] for group in grouped_reports
    })

    forecasts = {}

    for ward_id in ward_ids:
        forecasts[ward_id] = await fetch_ward_forecast(
            token, ward_id
        )
    
    return create_action_plan(grouped_reports, forecasts)