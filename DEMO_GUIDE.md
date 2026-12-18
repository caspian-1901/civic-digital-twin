# Civic Digital Twin — Demonstration Guide

## 1. Pre-Demonstration Checklist

- Docker Desktop is running.
- Root .env contains valid service secrets.
- models/best.pt is available.
- Controller account exists.
- Mumbai ward boundaries are loaded.
- Recent environmental observations are available.
- Sample garbage, pothole and waterlogging images are ready.
- Frontend mock mode is disabled.

## 2. Start All Services

### Terminal 1 — Backend, Database and Forecast

    cd ~/Projects/civic-digital-twin
    docker compose up -d db api forecast
    docker compose ps

### Terminal 2 — Vision

    cd ~/Projects/civic-digital-twin/vision
    .venv/bin/python -m uvicorn main:app --host 0.0.0.0 --port 8001

### Terminal 3 — Agent

    cd ~/Projects/civic-digital-twin/agent
    .venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8003

### Terminal 4 — Frontend

    cd ~/Projects/civic-digital-twin/frontend
    VITE_USE_MOCKS=false npm run dev -- --port 5173 --strictPort

Open http://localhost:5173 in Chrome.

Do not start duplicate service instances if they are already running.

## 3. Demonstration Sequence

### A. Citizen Reporting

1. Open the public citizen portal.
2. Select a clear civic issue photograph.
3. Provide a location within Mumbai.
4. Submit the report.
5. Show the detected issue, severity and submission confirmation.
6. Submit the same image at the same location again.
7. Demonstrate duplicate consolidation.

For controlled local testing, Chrome DevTools Sensors can
simulate the following location within Ward 14 (K/W):

    Latitude: 19.1177021468581
    Longitude: 72.83337773982154

Disclose that this is a simulated demonstration location.

### B. Controller Operations

1. Sign in using the controller account.
2. Show the Mumbai ward map.
3. Explain the unresolved reports and severity indicators.
4. Select the newly submitted report.
5. Show the corresponding ward-level forecast.

### C. Environmental Forecasting

Explain:

- OpenAQ PM2.5 observations.
- 24-hour historical input window.
- 48-hour LSTM prediction horizon.
- Direct and geographical proxy observations.
- PM2.5-based AQI sub-index conversion.
- Forecast timestamps and data freshness.

### D. AI-Assisted Action Planning

1. Generate the Agent action plan.
2. Show prioritised civic issues.
3. Explain severity and corroborating report counts.
4. Show municipal department recommendations.
5. Explain deterministic fallback when Gemini is unavailable.

Final Agent corrections and Gemini enhancement were integrated
and verified on December 10, 2026.

Explain that Gemini enhances recommendation wording while
deterministic logic controls priority rankings.

Gemini may omit some forecast provenance details. The
deterministic fallback retains explicit forecast source information.

### E. Closing the Feedback Loop

1. Resolve the newly submitted report.
2. Show the updated unresolved report list.
3. Explain resolution timestamps and response-time tracking.
4. Sign out.
5. Show that the protected Operations dashboard is unavailable.

## 4. Technical Results

### Forecasting

| Metric | Persistence | LSTM | MAE reduction |
|---|---:|---:|---:|
| Micro-average MAE | 7.6273 | 5.9373 | 22.16% |
| Macro-average MAE | 8.6916 | 6.7053 | 22.85% |

MAE values represent PM2.5 concentration errors in
micrograms per cubic metre.

### Backend

- 24 Mumbai administrative wards.
- 50-metre geospatial duplicate detection.
- PostgreSQL and PostGIS persistence.
- JWT controller authentication.
- Argon2id password hashing.
- 24 authentication test cases passed.

### Forecast Persistence

- 1,152 records per complete forecast snapshot.
- 4,608 records stored during December 9 testing.
- 5,760 records stored as of December 10.
- December 18 backfill successfully saved 1,152 records.
- Idempotent forecast backfill verified.

### Vision

- YOLO11n.
- Three civic issue classes.
- Successful smoke tests for all three classes.
- Detection confidence threshold: 0.20.

Individual detection confidence is not overall model accuracy.

## 5. Important Limitations

- Demonstration reports include synthetic data.
- Proxy forecasts are estimates.
- Direct observation coverage varies.
- PM2.5 AQI is not complete multi-pollutant AQI.
- The severe AQI band uses a project-specific approximation.
- The forecast horizon begins at the last observation.
- Environmental data refresh is manually triggered.
- Vision severity is an image-area heuristic.
- The application is a local academic prototype.
- A completely fresh installation has not been independently tested.

## 6. Demonstration-Day Data Freshness

Recent forecast inputs older than 24 hours are rejected.

If the data is stale, refresh the observations before
the demonstration using the configured OpenAQ API key:

    python3.11 -m services.forecast.refresh_recent_data
    docker compose up -d --build forecast
    python3.11 -m services.forecast.backfill_predictions

The backfill script prompts for controller credentials.

Do not modify timestamps to simulate fresh observations.

If recent observations are unavailable, historical forecasts
may be demonstrated through the explicit historical API mode.
Clearly identify these as historical predictions.

## 7. Shutdown

Stop the frontend, Vision and Agent terminals using Ctrl+C.

Stop Docker services safely:

    docker compose stop

Do not use docker compose down -v because it removes
persistent database volumes.

## 8. Final Acceptance

Baseline end-to-end integration has passed.

Final Agent corrections and Gemini enhancement have passed
integrated verification.

Final frontend refinements passed acceptance testing
on December 18, 2026.

- Direct and proxy forecast display verified.
- Future-only forecast timestamps verified.
- Citizen submission and controller resolution verified.
- Automatic response-time statistics refresh verified.
- PostgreSQL report persistence verified.
- AI Agent recommendation rendering verified.
- Latest forecast backfill completed for all 24 wards.

Gemini enhancement was independently verified on December 10,
but was not independently reverified on December 18.
