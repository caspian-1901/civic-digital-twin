import os
import math
import json
from datetime import datetime, timedelta
from urllib.request import urlopen

import psycopg

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://civic:civic@localhost:5432/civic",
)

FORECAST_URL = os.getenv(
    "FORECAST_URL",
    "http://localhost:8002/forecast",
)


def fetch_forecast(ward_id, metric):

    url = (
        f"{FORECAST_URL}?ward_id={ward_id}"
        f"&hours=48&metric={metric}&source=recent"
    )

    with urlopen(url, timeout=60) as response:
        data = json.load(response)
        headers = dict(
            (key.lower(), value)
            for key, value in response.headers.items()
        )

    assert len(data) == 48
    assert headers["x-ward-id"] == str(ward_id)
    assert headers["x-forecast-metric"] == metric
    assert headers["x-forecast-source"] == "recent"

    assert all(
        math.isfinite(row["value"])
        and row["value"] >= 0
        for row in data
    )

    return data, headers


rows = []

with psycopg.connect(DATABASE_URL) as conn:

    with conn.cursor() as cur:

        cur.execute("SELECT id, name FROM wards")

        ward_ids = {
            name: ward_id
            for ward_id, name in cur.fetchall()
        }

        assert len(ward_ids) == 24

        for ward_id in range(1, 25):

            pm25, pm_headers = fetch_forecast(
                ward_id, "pm25"
            )

            aqi, aqi_headers = fetch_forecast(
                ward_id, "aqi"
            )

            for key in [
                "x-source-ward",
                "x-input-end",
                "x-proxy-used",
            ]:
                assert pm_headers[key] == aqi_headers[key]

            source_name = pm_headers["x-source-ward"]
            source_id = ward_ids[source_name]

            proxy_used = (
                pm_headers["x-proxy-used"] == "true"
            )

            assert proxy_used == (ward_id != source_id)

            input_end = datetime.fromisoformat(
                pm_headers["x-input-end"]
            )

            for hour, (p, a) in enumerate(
                zip(pm25, aqi), start=1
            ):

                assert p["ts"] == a["ts"]

                forecast_ts = datetime.fromisoformat(
                    p["ts"]
                )

                assert forecast_ts == (
                    input_end + timedelta(hours=hour)
                )

                assert 0 <= a["value"] <= 500
                assert float(a["value"]).is_integer()

                rows.append((
                    ward_id,
                    source_id,
                    proxy_used,
                    input_end,
                    forecast_ts,
                    float(p["value"]),
                    int(a["value"]),
                ))

            print(
                f"PASS: Ward {ward_id:02d} | "
                f"Source: {source_name} | "
                "48 records prepared",
                flush=True,
            )

        assert len(rows) == 1152

        cur.executemany(
            """
            INSERT INTO forecast_predictions (
                ward_id,
                source_ward_id,
                proxy_used,
                input_end,
                forecast_ts,
                pm25,
                pm25_aqi
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)

            ON CONFLICT (
                ward_id, input_end, forecast_ts
            )
            DO UPDATE SET
                source_ward_id = EXCLUDED.source_ward_id,
                proxy_used = EXCLUDED.proxy_used,
                pm25 = EXCLUDED.pm25,
                pm25_aqi = EXCLUDED.pm25_aqi,
                generated_at = NOW()
            """,
            rows,
        )

    conn.commit()

print("\n===== BACKFILL COMPLETE =====")
print("Wards processed: 24")
print("Forecast records saved:", len(rows))
print("PM2.5 predictions: 1152")
print("AQI sub-index predictions: 1152")
