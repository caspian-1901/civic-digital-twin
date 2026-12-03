# AI Digital Twin for Smart Cities

Closed-loop urban digital twin combining citizen civic-issue reporting,
air-quality forecasting, and an agentic decision layer.

## Team and branches
| Person | Area | Branch |
|---|---|---|
| 1 | Backend, database, forecasting | `feat/backend` |
| 2 | Vision, deduplication, agent | `feat/models` |
| 3 | Frontend | `feat/frontend` |
| 4 | Report, QA | `docs/report` |

## Python version
Use 3.11. Not 3.13 — torch and ultralytics have wheel availability issues.

## Ports
| Service | Port |
|---|---|
| API + DB | 8000 |
| Vision | 8001 |
| Forecast | 8002 |
| Agent | 8003 |
| Frontend | 5173 |

## Setup
### Backend, Database and Forecast Setup

Prerequisites:
- Python 3.11
- Docker Desktop
- Git

Run the following commands from the repository root.

#### 1. Start the services

```bash
docker compose up -d --build
```

#### 2. Install database initialization dependencies

```bash
python3.11 -m pip install -r db/requirements.txt
```

#### 3. Load Mumbai ward boundaries

```bash
python3.11 db/load_wards.py
```

This loads all 24 Mumbai administrative wards.
The script can be safely rerun without deleting existing reports.

#### 4. Generate demonstration data

```bash
python3.11 -m db.seed
```

This creates 50 synthetic civic reports across all 24 wards,
including 35 unresolved and 15 resolved reports.

#### 5. Verify the services

```bash
curl http://localhost:8000/health
curl "http://localhost:8000/reports?resolved=false"
curl http://localhost:8000/stats/response-times
curl "http://localhost:8002/forecast?ward_id=14&hours=48"
```

#### Forecasting Model

- Architecture: LSTM
- Input window: 24 hours
- Forecast horizon: 48 hours
- Ward coverage: 24/24 using direct observations or proxy wards
- Chronological training and testing split
- Model and scaler included in the repository

| Evaluation | Persistence MAE | LSTM MAE | Error reduction |
|---|---:|---:|---:|
| Micro-average | 7.6273 | 5.9373 | 22.16% |
| Macro-average | 8.6916 | 6.7053 | 22.85% |

#### Current Limitations

- Forecast values represent PM2.5 concentration in micrograms
  per cubic metre, not a converted AQI index.
- Forecast timestamps are based on the latest available
  historical observations rather than live measurements.
- Wards without sufficient observations use proxy wards.
- Forecasts are generated on demand; persisted forecast
  backfilling is not yet implemented.
- Citizen image submission requires the Vision service.
- Full end-to-end team integration remains to be verified.
- The Vision service URL can be configured using VISION_URL.
  The default Docker configuration targets port 8001 on
  the host through host.docker.internal.


## Updated Forecasting Pipeline

The forecasting service supports recent OpenAQ observations
and historical model inputs for all 24 Mumbai wards.

### Forecast API

Recent PM2.5 predictions:
GET /forecast?ward_id=14&hours=48&metric=pm25

Recent PM2.5-based AQI predictions:
GET /forecast?ward_id=14&hours=48&metric=aqi

Historical predictions:
GET /forecast?ward_id=14&hours=48&source=historical

Default metric: pm25
Default source: recent

The original JSON response structure is preserved.

### Refreshing OpenAQ Data

Install refresh dependencies:

    python3.11 -m pip install -r services/forecast/requirements-refresh.txt

Copy the environment template:

    cp services/forecast/.env.example services/forecast/.env

Set OPENAQ_API_KEY in the new .env file.
Never commit actual API credentials.

Refresh observations and geographical fallback mappings:

    python3.11 -m services.forecast.refresh_recent_data

Rebuild the forecasting service:

    docker compose up -d --build forecast

The refresh pipeline queries 45 known sensors, cleans
measurements, aggregates station-level observations into
ward-hourly observations, identifies continuous 24-hour
input sequences, and recalculates geographical proxies.

### Forecast Provenance

The API provides the following HTTP response headers:

- X-Ward-ID
- X-Source-Ward
- X-Proxy-Used
- X-Input-End
- X-Input-Age-Hours
- X-Future-Hours
- X-Forecast-Metric
- X-Forecast-Source

These headers identify the source observations, geographical
proxy usage, input freshness and remaining future horizon.

### Persistent Forecast Storage

For existing databases, apply the forecast schema:

    docker compose exec -T db psql -v ON_ERROR_STOP=1 -U civic -d civic < db/forecast_schema.sql

New database installations include this table in db/schema.sql.

Install database dependencies if required:

    python3.11 -m pip install -r db/requirements.txt

Backfill forecasts:

    python3.11 -m services.forecast.backfill_predictions

Each complete backfill stores 1,152 records:
24 wards multiplied by 48 hourly predictions.

Each record contains PM2.5, its AQI sub-index, forecast
timestamp, input timestamp and source ward information.

Repeating a backfill using the same input timestamps updates
existing records without creating duplicates.

### Model Evaluation

| Evaluation | Persistence MAE | LSTM MAE | Error Reduction |
|---|---:|---:|---:|
| Micro | 7.6273 | 5.9373 | 22.16% |
| Macro | 8.6916 | 6.7053 | 22.85% |

MAE is measured in PM2.5 concentration (micrograms per cubic
metre), not AQI units.

### Verified Results

- Forecast coverage: 24 of 24 wards.
- PM2.5 predictions validated: 1,152.
- AQI sub-index predictions validated: 1,152.
- Persistent forecast records: 1,152.
- Latest tested direct coverage: 13 wards.
- Latest tested geographical proxy coverage: 11 wards.
- Backfill duplicate prevention: passed.
- Updated database schema compatibility: passed.

### Known Limitations

- AQI estimates represent the PM2.5 sub-index, not a complete
  multi-pollutant AQI.
- The severe AQI band uses a project-specific approximation.
- Geographical proxy forecasts are estimates, not direct
  measurements from the requested ward.
- Direct and proxy coverage can change after each refresh.
- Recent input older than 24 hours is rejected.
- The 48-hour forecast horizon starts at the last observed
  measurement, not the current time.
- Consumers should filter elapsed timestamps when displaying
  future predictions.
- Data refresh and database backfill are manually triggered.
- The forecasting API generates predictions on demand.
- The sensor inventory is fixed until metadata is updated.
- Full integration with vision, agent and frontend services
  requires group-level testing.

