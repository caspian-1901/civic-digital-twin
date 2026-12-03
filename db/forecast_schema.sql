CREATE TABLE IF NOT EXISTS forecast_predictions (
    id BIGSERIAL PRIMARY KEY,

    ward_id INTEGER NOT NULL
        REFERENCES wards(id),

    source_ward_id INTEGER NOT NULL
        REFERENCES wards(id),

    proxy_used BOOLEAN NOT NULL,

    input_end TIMESTAMPTZ NOT NULL,

    forecast_ts TIMESTAMPTZ NOT NULL,

    pm25 DOUBLE PRECISION NOT NULL
        CHECK (pm25 >= 0),

    pm25_aqi INTEGER NOT NULL
        CHECK (pm25_aqi BETWEEN 0 AND 500),

    generated_at TIMESTAMPTZ NOT NULL
        DEFAULT NOW(),

    CHECK (forecast_ts > input_end),

    CHECK (
        proxy_used = (ward_id <> source_ward_id)
    ),

    UNIQUE (ward_id, input_end, forecast_ts)
);

CREATE INDEX IF NOT EXISTS idx_forecast_ward_time
ON forecast_predictions (ward_id, forecast_ts);
