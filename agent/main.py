
import os
import asyncio
import json
from pathlib import Path
from datetime import datetime, timezone

import jwt
from google import genai
from dotenv import load_dotenv

from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware

# Load environment variables from the project root .env file
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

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

# Gemini configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
GEMINI_TIMEOUT = 10.0

# JWT configuration — must match the Main API
JWT_ALGORITHM = "HS256"
JWT_ISSUER = "civic-digital-twin"
JWT_AUDIENCE = "civic-controller"

bearer_scheme = HTTPBearer(auto_error=False)


# --------------------------------------------------
# AUTHENTICATION
# --------------------------------------------------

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

    subject = payload.get("sub")

    if (
        not isinstance(subject, str)
        or not subject.isdigit()
        or int(subject) <= 0
    ):
        raise unauthorized()

    if payload.get("role") != "controller":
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


# --------------------------------------------------
# MAIN API INTEGRATION
# --------------------------------------------------

async def fetch_unresolved_reports(token: str):
    import httpx

    try:
        async with httpx.AsyncClient(
            timeout=REQUEST_TIMEOUT
        ) as client:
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


# --------------------------------------------------
# FORECAST API INTEGRATION
# --------------------------------------------------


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

    return {
        "items": response.json(),
        "metadata": {
            "ward_id": response.headers.get("X-Ward-ID"),
            "source_ward": response.headers.get("X-Source-Ward"),
            "proxy_used": response.headers.get("X-Proxy-Used"),
            "input_end": response.headers.get("X-Input-End"),
            "input_age_hours": response.headers.get(
                "X-Input-Age-Hours"
            ),
            "future_hours": response.headers.get("X-Future-Hours"),
            "metric": response.headers.get("X-Forecast-Metric"),
            "source": response.headers.get("X-Forecast-Source"),
        },
    }



# --------------------------------------------------
# REPORT GROUPING
# --------------------------------------------------

def group_reports(reports: list):
    grouped = {}

    for report in reports:
        key = (
            report["ward_id"],
            report["issue_class"],
        )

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

        if severity_order.get(
            report["severity"], 0
        ) > severity_order.get(
            grouped[key]["severity"], 0
        ):
            grouped[key]["severity"] = report["severity"]

    return list(grouped.values())


# --------------------------------------------------
# AQI-BASED PRIORITY SCORING
# --------------------------------------------------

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

    severity_score = severity_scores.get(
        group["severity"], 0
    )

    report_score = min(
        group["total_reports"], 10
    ) // 2

    aqi_boost = (
        calculate_aqi_boost(peak_aqi)
        if group["issue"].lower() in {"garbage", "waterlogging"}
        else 0
    )

    return severity_score + report_score + aqi_boost


# --------------------------------------------------
# DETERMINISTIC MUNICIPAL ACTIONS
# --------------------------------------------------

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


# --------------------------------------------------
# DETERMINISTIC ACTION PLAN
# --------------------------------------------------


def create_action_plan(grouped_reports: list, forecasts: dict):
    plan = []
    now = datetime.now(timezone.utc)

    for group in grouped_reports:
        ward_id = group["ward_id"]
        issue = group["issue"]

        forecast_data = forecasts.get(ward_id)
        peak_aqi = None
        metadata = {}

        if forecast_data:
            forecast_items = forecast_data.get("items", [])
            metadata = forecast_data.get("metadata", {})

            future_aqi_values = []

            for item in forecast_items:
                try:
                    timestamp = datetime.fromisoformat(
                        item["ts"].replace("Z", "+00:00")
                    )

                    # Forecast API timestamps are UTC.
                    if timestamp.tzinfo is None:
                        timestamp = timestamp.replace(
                            tzinfo=timezone.utc
                        )

                    if timestamp > now:
                        value = float(item["value"])
                        future_aqi_values.append(value)

                except (KeyError, TypeError, ValueError):
                    continue

            if future_aqi_values:
                peak_aqi = max(future_aqi_values)

        justification = (
            f'{group["severity"].capitalize()} severity, '
            f'{group["total_reports"]} corroborating reports '
            f'across {group["locations"]} report records'
        )

        if peak_aqi is not None:
            justification += f", future forecast peak AQI: {peak_aqi}"
        else:
            justification += ", future AQI forecast unavailable"

        if metadata:
            proxy_used = (metadata.get("proxy_used") or "").lower() == "true"
            source_ward = metadata.get("source_ward")
            forecast_source = metadata.get("source")
            input_age = metadata.get("input_age_hours")

            if proxy_used and source_ward:
                justification += (
                    f", forecast based on proxy ward {source_ward}"
                )
            elif source_ward:
                justification += ", forecast based on the requested ward"

            if forecast_source:
                justification += f", forecast source: {forecast_source}"

            if input_age:
                justification += f", input data age: {input_age} hours"

        plan.append({
            "ward": f"Ward {ward_id}",
            "issue": issue,
            "priority": calculate_priority_score(
                group, peak_aqi
            ),
            "action": get_recommended_action(issue),
            "justification": justification,
        })

    # Priority is calculated deterministically
    plan.sort(
        key=lambda item: item["priority"],
        reverse=True,
    )

    # Convert scores into priority ranks
    for index, item in enumerate(plan, start=1):
        item["priority"] = index

    return plan


# --------------------------------------------------
# GEMINI ACTION PLAN ENHANCEMENT
# --------------------------------------------------

async def enhance_action_plan(plan: list):
    # Use deterministic plan if Gemini is not configured
    if not GEMINI_API_KEY or not plan:
        return plan

    prompt = f"""
You are an AI assistant for a municipal civic issue management system.

Review the following deterministic action plan:

{json.dumps(plan, indent=2)}

For every item, generate:
- index: the original zero-based item index
- action: a practical, specific municipal response
- justification: a concise explanation based only on the supplied data

Rules:
1. Do not change or reorder priorities.
2. Do not invent facts, resources, locations or observations.
3. Do not claim that an action has already been completed.
4. Keep recommendations realistic and actionable.
5. Return exactly one recommendation for every input item.
6. Preserve the original meaning of each issue.
7. Use AQI information only when it is relevant to the issue.
8. If the justification mentions a proxy ward, explicitly retain
   that distinction. Do not describe proxy data as direct observations
   from the requested ward.
9. Treat forecast AQI as predicted information, not observed AQI.
10. Do not remove or contradict forecast-source or input-data-age
    limitations when they are provided.
11. Return ONLY valid JSON in this format:

{{
  "recommendations": [
    {{
      "index": 0,
      "action": "Recommended action",
      "justification": "Reason for recommendation"
    }}
  ]
}}
"""

    try:
        # Create Gemini client inside try so initialization
        # failures also trigger deterministic fallback.
        client = genai.Client(
            api_key=GEMINI_API_KEY
        )

        response = await asyncio.wait_for(
            asyncio.to_thread(
                client.models.generate_content,
                model=GEMINI_MODEL,
                contents=prompt,
            ),
            timeout=GEMINI_TIMEOUT,
        )

        if not response.text:
            return plan

        result = json.loads(response.text)

        # Validate the overall response structure
        if not isinstance(result, dict):
            return plan

        recommendations = result.get("recommendations")

        if not isinstance(recommendations, list):
            return plan

        if len(recommendations) != len(plan):
            return plan

        enhanced_plan = [
            dict(item) for item in plan
        ]

        seen = set()

        for recommendation in recommendations:

            if not isinstance(recommendation, dict):
                return plan

            index = recommendation.get("index")
            action = recommendation.get("action")
            justification = recommendation.get("justification")

            # Validate the index
            if (
                not isinstance(index, int)
                or isinstance(index, bool)
                or index < 0
                or index >= len(plan)
                or index in seen
            ):
                return plan

            # Validate the generated text
            if (
                not isinstance(action, str)
                or not action.strip()
                or len(action) > 240
                or not isinstance(justification, str)
                or not justification.strip()
                or len(justification) > 500
            ):
                return plan

            seen.add(index)

            # Only action and justification can be changed.
            # Ward, issue and priority remain untouched.
            enhanced_plan[index]["action"] = action.strip()
            enhanced_plan[index]["justification"] = (
                justification.strip()
            )

        # Every original plan item must have one recommendation
        if len(seen) != len(plan):
            return plan

        return enhanced_plan

    except Exception as error:
        print(
            "Gemini enhancement unavailable: "
            f"{type(error).__name__}: {error}"
        )

        # Always fall back to the deterministic action plan
        return plan


# --------------------------------------------------
# API ENDPOINTS
# --------------------------------------------------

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
    if (
        credentials is None
        or credentials.scheme.lower() != "bearer"
    ):
        raise unauthorized()

    token = credentials.credentials

    verify_access_token(token)

    # Fetch unresolved reports from Main API
    reports = await fetch_unresolved_reports(token)

    if not reports:
        return []

    # Group reports by ward and issue
    grouped_reports = group_reports(reports)

    ward_ids = sorted({
        group["ward_id"]
        for group in grouped_reports
    })

    # Fetch AQI forecasts for the relevant wards
    forecasts = {}

    for ward_id in ward_ids:
        forecasts[ward_id] = await fetch_ward_forecast(
            token,
            ward_id,
        )

    # Generate deterministic plan first
    plan = create_action_plan(
        grouped_reports,
        forecasts,
    )

    # Enhance action and justification using Gemini.
    # Priority ranking remains deterministic.
    return await enhance_action_plan(plan)
