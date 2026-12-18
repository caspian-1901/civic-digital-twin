from pathlib import Path
import pickle
from typing import Literal
from services.forecast.aqi import forecast_aqi
from services.shared.auth import require_controller

import numpy as np
import pandas as pd
import tensorflow as tf
from fastapi import FastAPI, HTTPException, Query, Response, Depends
from fastapi.middleware.cors import CORSMiddleware


BASE_DIR = Path(__file__).resolve().parent

MODEL_PATH = BASE_DIR / "final_lstm_model.keras"
SCALER_PATH = BASE_DIR / "final_pm25_scaler.pkl"
DATA_PATH = BASE_DIR / "ward_hourly_observed.csv"
FALLBACK_PATH = BASE_DIR / "ward_fallbacks.csv"

RECENT_DATA_PATH = BASE_DIR / "recent_ward_hourly.csv"
RECENT_FALLBACK_PATH = BASE_DIR / "recent_ward_fallbacks.csv"

MAX_INPUT_AGE_HOURS = 24

# BMC administrative ward IDs from the validated ward GeoJSON.
WARD_ID_TO_NAME = {
    1: "A",
    2: "B",
    3: "C",
    4: "D",
    5: "E",
    6: "F/S",
    7: "G/S",
    8: "F/N",
    9: "G/N",
    10: "N",
    11: "R/C",
    12: "S",
    13: "T",
    14: "K/W",
    15: "R/N",
    16: "M/E",
    17: "M/W",
    18: "H/E",
    19: "K/E",
    20: "P/S",
    21: "P/N",
    22: "R/S",
    23: "H/W",
    24: "L",
}


app = FastAPI(
    title="Civic Digital Twin Forecast Service",
    version="1.0.0",
)

# Required by CONTRACTS.md
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
    expose_headers=[
        "X-Ward-ID",
        "X-Source-Ward",
        "X-Proxy-Used",
        "X-Input-End",
        "X-Input-Age-Hours",
        "X-Future-Hours",
        "X-Forecast-Metric",
        "X-Forecast-Source",
    ],
)


# Load model and scaler once when the service starts.
model = tf.keras.models.load_model(MODEL_PATH)

with open(SCALER_PATH, "rb") as f:
    scaler = pickle.load(f)


# Load and prepare ward-hourly observations.
observations = pd.read_csv(DATA_PATH)
observations["datetime_utc"] = pd.to_datetime(
    observations["datetime_utc"],
    utc=True,
)
observations = observations.sort_values(
    ["ward_name", "datetime_utc"]
).reset_index(drop=True)

fallbacks = pd.read_csv(FALLBACK_PATH)

WARD_ID_TO_PROXY = dict(
    zip(
        fallbacks["ward_id"].astype(int),
        fallbacks["proxy_ward_name"].astype(str),
    )
)

recent_observations = pd.read_csv(RECENT_DATA_PATH)

recent_observations["datetime_utc"] = pd.to_datetime(
    recent_observations["datetime_utc"],
    utc=True,
)

recent_observations = recent_observations.sort_values(
    ["ward_name", "datetime_utc"]
).reset_index(drop=True)

recent_fallbacks = pd.read_csv(RECENT_FALLBACK_PATH)

RECENT_WARD_ID_TO_PROXY = dict(
    zip(
        recent_fallbacks["ward_id"].astype(int),
        recent_fallbacks["proxy_ward_name"].astype(str),
    )
)


def latest_contiguous_24_hours(
    ward_name: str,
    dataset: pd.DataFrame,
) -> pd.DataFrame:
    """
    Return the most recent 24 consecutive hourly PM2.5 observations
    for the requested ward.
    """
    ward_df = dataset[
        dataset["ward_name"] == ward_name
    ].copy()

    if ward_df.empty:
        raise HTTPException(
            status_code=404,
            detail=f"No observed PM2.5 data available for ward {ward_name}",
        )

    ward_df = ward_df.sort_values("datetime_utc").reset_index(drop=True)

    # A new run starts whenever the gap is not exactly one hour.
    gaps = ward_df["datetime_utc"].diff()
    run_id = gaps.ne(pd.Timedelta(hours=1)).cumsum()
    ward_df["run_id"] = run_id

    runs = ward_df.groupby("run_id", sort=False)

    valid_runs = [
        run.copy()
        for _, run in runs
        if len(run) >= 24
    ]

    if not valid_runs:
        raise HTTPException(
            status_code=422,
            detail=f"Ward {ward_name} has no continuous 24-hour input sequence",
        )

    latest_run = max(
        valid_runs,
        key=lambda x: x["datetime_utc"].max(),
    )

    return latest_run.tail(24).copy()


@app.get("/forecast", dependencies=[Depends(require_controller)])
def get_forecast(
    response: Response,
    ward_id: int = Query(..., ge=1, le=24),
    hours: int = Query(48, ge=1, le=48),
    metric: Literal["pm25", "aqi"] = Query("pm25"),
    source: Literal["recent", "historical"] = Query("recent"),
):
    if ward_id not in WARD_ID_TO_NAME:
        raise HTTPException(
            status_code=400,
            detail="Invalid ward_id",
        )

    ward_name = WARD_ID_TO_NAME[ward_id]
    if source == "recent":
        dataset = recent_observations
        mapping = RECENT_WARD_ID_TO_PROXY
    else:
        dataset = observations
        mapping = WARD_ID_TO_PROXY

    source_ward_name = mapping.get(ward_id, ward_name)

    latest_24 = latest_contiguous_24_hours(
        source_ward_name,
        dataset,
    )

    last_observed = latest_24["datetime_utc"].iloc[-1]

    if source == "recent":
        age_hours = (
            pd.Timestamp.now(tz="UTC") - last_observed
        ).total_seconds() / 3600

        if age_hours > MAX_INPUT_AGE_HOURS or age_hours < 0:
            raise HTTPException(
                status_code=503,
                detail=(
                    "Recent forecast input is unavailable or stale. "
                    "Refresh observations before forecasting."
                ),
            )

    input_values = latest_24["pm25"].to_numpy(
        dtype=np.float32
    ).reshape(-1, 1)

    if len(input_values) != 24:
        raise HTTPException(
            status_code=500,
            detail="Forecast input must contain exactly 24 hourly observations",
        )

    scaled_input = scaler.transform(input_values)

    model_input = scaled_input.reshape(1, 24, 1)

    scaled_prediction = model.predict(
        model_input,
        verbose=0,
    )[0]

    prediction = scaler.inverse_transform(
        scaled_prediction.reshape(-1, 1)
    ).reshape(-1)

    # PM2.5 cannot be negative.
    prediction = np.maximum(prediction, 0)


    if metric == "aqi":
        prediction = forecast_aqi(
            input_values.reshape(-1),
            prediction,
        )

    result = []

    for hour in range(1, hours + 1):
        forecast_ts = last_observed + pd.Timedelta(hours=hour)

        result.append(
            {
                "ts": forecast_ts.isoformat(),
                "value": round(float(prediction[hour - 1]), 2),
            }
        )

    now = pd.Timestamp.now(tz="UTC")

    input_age = (
        now - last_observed
    ).total_seconds() / 3600

    future_hours = sum(
        pd.Timestamp(row["ts"]) > now
        for row in result
    )

    response.headers["X-Ward-ID"] = str(ward_id)
    response.headers["X-Source-Ward"] = source_ward_name
    response.headers["X-Proxy-Used"] = str(
        source_ward_name != ward_name
    ).lower()

    response.headers["X-Input-End"] = (
        last_observed.isoformat()
    )

    response.headers["X-Input-Age-Hours"] = (
        f"{input_age:.2f}"
    )

    response.headers["X-Future-Hours"] = str(future_hours)
    response.headers["X-Forecast-Metric"] = metric
    response.headers["X-Forecast-Source"] = source

    return result
