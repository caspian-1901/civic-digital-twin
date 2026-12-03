import os
import time
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import requests
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parent.parent

load_dotenv(BASE_DIR / ".env")
load_dotenv(REPO_ROOT / ".env")

API_KEY = os.getenv("OPENAQ_API_KEY")

if not API_KEY:
    raise ValueError("OPENAQ_API_KEY is missing")

metadata = pd.read_csv(
    BASE_DIR / "sensor_metadata.csv"
)

end = pd.Timestamp.now(tz="UTC").floor("h")
start = end - pd.Timedelta(days=7)

session = requests.Session()
session.headers.update({"X-API-Key": API_KEY})

rows = []
failed = []

print("Starting recent OpenAQ data refresh")
print("From:", start)
print("To:", end)

# 1. Download recent sensor observations.

for i, (_, sensor) in enumerate(metadata.iterrows(), 1):

    sensor_id = int(sensor["sensor_id"])
    results = None

    for attempt in range(3):

        try:
            response = session.get(
                f"https://api.openaq.org/v3/sensors/{sensor_id}/hours",
                params={
                    "datetime_from": start.isoformat(),
                    "datetime_to": end.isoformat(),
                    "limit": 1000,
                },
                timeout=60,
            )

            if response.status_code == 200:
                results = response.json().get("results", [])
                break

            if response.status_code in (401, 403):
                raise RuntimeError("OpenAQ authentication failed")

            if response.status_code == 429 or response.status_code >= 500:
                time.sleep(10 * (attempt + 1))
                continue

            break

        except requests.RequestException:
            time.sleep(5 * (attempt + 1))

    if results is None:
        failed.append(sensor_id)
        continue

    for record in results:

        ts = (
            record.get("period", {})
            .get("datetimeFrom", {})
            .get("utc")
        )

        rows.append({
            "datetime_utc": ts,
            "sensor_id": sensor_id,
            "location_id": sensor["location_id"],
            "ward_gid": sensor["ward_gid"],
            "ward_name": sensor["ward_name"],
            "pm25": record.get("value"),
        })

    print(
        f"[{i}/{len(metadata)}] "
        f"Ward {sensor['ward_name']} | "
        f"{len(results)} observations",
        flush=True,
    )

    time.sleep(0.5)

if failed:
    raise RuntimeError(
        f"Refresh incomplete. Failed sensors: {failed}. "
        "Existing datasets preserved."
    )

if not rows:
    raise RuntimeError("No observations downloaded")

# 2. Clean observations.

raw = pd.DataFrame(rows)

raw["datetime_utc"] = pd.to_datetime(
    raw["datetime_utc"],
    utc=True,
    errors="coerce",
)

raw["pm25"] = pd.to_numeric(
    raw["pm25"], errors="coerce"
)

raw = raw.dropna(
    subset=["datetime_utc", "pm25"]
)

raw = raw[
    np.isfinite(raw["pm25"])
    & raw["pm25"].ge(0)
    & raw["datetime_utc"].ge(start)
    & raw["datetime_utc"].lt(end)
].copy()

raw = raw.drop_duplicates(
    subset=["sensor_id", "datetime_utc"]
)

raw["datetime_utc"] = (
    raw["datetime_utc"]
    .dt.tz_convert("Asia/Kolkata")
    .dt.floor("h")
    .dt.tz_convert("UTC")
)

# 3. Aggregate sensor -> station -> ward.

station = (
    raw.groupby(
        [
            "ward_gid",
            "ward_name",
            "location_id",
            "datetime_utc",
        ],
        as_index=False,
    )
    .agg(pm25=("pm25", "median"))
)

ward = (
    station.groupby(
        [
            "ward_gid",
            "ward_name",
            "datetime_utc",
        ],
        as_index=False,
    )
    .agg(
        pm25=("pm25", "median"),
        stations_reporting=("location_id", "nunique"),
    )
)

ward = ward.sort_values(
    ["ward_name", "datetime_utc"]
)

# 4. Identify fresh continuous input sequences.

now = pd.Timestamp.now(tz="UTC")
ready = {}

for name, group in ward.groupby("ward_name"):

    group = group.sort_values("datetime_utc").copy()

    group["run_id"] = (
        group["datetime_utc"]
        .diff()
        .ne(pd.Timedelta(hours=1))
        .cumsum()
    )

    valid = [
        run
        for _, run in group.groupby("run_id")
        if len(run) >= 24
    ]

    if not valid:
        continue

    latest = max(
        run["datetime_utc"].max()
        for run in valid
    )

    age = (now - latest).total_seconds() / 3600

    if 0 <= age <= 24:
        ready[name] = latest

if not ready:
    raise RuntimeError(
        "No fresh continuous input sequences available. "
        "Existing datasets preserved."
    )

# 5. Recalculate geographical fallback mapping.

wards = gpd.read_file(
    REPO_ROOT / "db/BMC_Wards.geojson"
)

wards = wards.rename(
    columns={
        "gid": "ward_id",
        "name": "ward_name",
    }
)

wards["ward_id"] = wards["ward_id"].astype(int)

wards = wards.to_crs(epsg=32643)
wards["centroid"] = wards.geometry.centroid

covered = wards[
    wards["ward_name"].isin(ready)
].copy()

assert not covered.empty

mapping = []

for _, current in wards.iterrows():

    direct = current["ward_name"] in ready

    if direct:
        nearest = current
        distance = 0.0
    else:
        candidates = covered.copy()

        candidates["distance_m"] = (
            candidates["centroid"]
            .distance(current["centroid"])
        )

        nearest = candidates.sort_values(
            ["distance_m", "ward_id"]
        ).iloc[0]

        distance = float(nearest["distance_m"])

    mapping.append({
        "ward_id": int(current["ward_id"]),
        "ward_name": current["ward_name"],
        "has_direct_data": direct,
        "proxy_ward_id": int(nearest["ward_id"]),
        "proxy_ward_name": nearest["ward_name"],
        "distance_m": round(distance, 1),
    })

fallbacks = pd.DataFrame(mapping).sort_values("ward_id")

# 6. Validate before saving.

assert len(fallbacks) == 24
assert set(fallbacks["ward_id"]) == set(range(1, 25))
assert fallbacks["ward_id"].is_unique

assert set(fallbacks["proxy_ward_name"]).issubset(
    set(ready)
)

assert not ward.duplicated(
    subset=["ward_name", "datetime_utc"]
).any()

assert np.isfinite(ward["pm25"]).all()
assert ward["pm25"].ge(0).all()

# 7. Save validated datasets.

ward_tmp = BASE_DIR / "recent_ward_hourly.csv.tmp"
fallback_tmp = BASE_DIR / "recent_ward_fallbacks.csv.tmp"

ward.to_csv(ward_tmp, index=False)
fallbacks.to_csv(fallback_tmp, index=False)

ward_tmp.replace(BASE_DIR / "recent_ward_hourly.csv")
fallback_tmp.replace(BASE_DIR / "recent_ward_fallbacks.csv")

print("\n===== REFRESH COMPLETE =====")
print("Clean sensor observations:", len(raw))
print("Ward-hour observations:", len(ward))
print("Reporting wards:", ward["ward_name"].nunique())
print("Direct forecast-ready wards:", len(ready))
print("Proxy wards:", 24 - len(ready))
print("Total mapped wards:", len(fallbacks))
print("Latest observation:", ward["datetime_utc"].max())

print("\nLatest valid input by source ward:")

for name, ts in sorted(ready.items()):
    print(name, ts)

print("\nBoth forecasting datasets updated successfully.")
