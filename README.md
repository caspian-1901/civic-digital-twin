# AI Digital Twin for Smart Cities

A closed-loop urban digital twin combining citizen civic-issue
reporting, computer vision, ward-level air-quality forecasting,
and AI-assisted municipal action planning.

The platform enables municipal authorities to identify civic
issues, assess severity, monitor environmental conditions,
prioritise interventions, and record resolution outcomes.

## 1. Team Responsibilities

| Person | Responsibility | Branch |
|---|---|---|
| 1 | Backend, database, forecasting and authentication | feat/backend, feat/auth |
| 2 | Vision, deduplication and Agent | feat/models |
| 3 | Frontend | feat/frontend |
| 4 | Documentation and QA | docs/report |

## 2. Technology Stack

- Python 3.11 and FastAPI
- PostgreSQL 16 and PostGIS 3.4
- YOLO11n, Ultralytics and PyTorch
- TensorFlow and LSTM forecasting
- OpenAQ environmental observations
- Google Gemini API
- React, Vite and Leaflet
- JWT authentication and Argon2id password hashing
- Docker Compose
- Git and GitHub

## 3. Service Architecture

| Service | Port | Responsibility |
|---|---:|---|
| Backend API | 8000 | Reports, authentication and resolution |
| Vision API | 8001 | Image detection and severity estimation |
| Forecast API | 8002 | PM2.5 and AQI sub-index forecasting |
| Agent API | 8003 | Prioritisation and action planning |
| Frontend | 5173 | Citizen portal and controller dashboard |
| PostgreSQL | 5432 | Persistent geospatial database |

### Application Workflow

1. Citizens submit photographs and geographical coordinates.
2. The Vision service detects the civic issue and severity.
3. The backend identifies the corresponding Mumbai ward.
4. Nearby unresolved reports of the same class are consolidated.
5. Controllers review reports and environmental forecasts.
6. The Agent generates prioritised municipal recommendations.
7. Controllers resolve reports.
8. Resolution outcomes and response times are stored.

## 4. Project Structure

    civic-digital-twin/
    ├── agent/
    ├── vision/
    ├── models/
    │   └── best.pt
    ├── db/
    ├── services/
    │   ├── api/
    │   ├── forecast/
    │   └── shared/
    ├── frontend/
    ├── docker-compose.yml
    ├── .env.example
    ├── AUTH_SETUP.md
    ├── CONTRACTS.md
    └── README.md

YOLO model weights are distributed separately and are not
committed to Git.

## 5. Prerequisites

- Python 3.11
- Node.js 22 and npm
- Docker Desktop with Docker Compose
- Git
- Trained YOLO weights: best.pt
- OpenAQ API key for refreshing environmental observations
- Gemini API key for optional LLM enhancement

Clone the repository:

    git clone https://github.com/caspian-1901/civic-digital-twin.git
    cd civic-digital-twin

The following setup commands use macOS/Linux shell syntax.

Windows users can create Python environments using
py -3.11 -m venv and activate them through the corresponding
Scripts/Activate.ps1 file.

## 6. Environment Configuration

Create a root .env file using .env.example.

    cp .env.example .env

Generate two distinct random secrets using:

    python3.11 -c "import secrets; print(secrets.token_hex(32))"

Run the command twice and assign separate values to
JWT_SECRET and VISION_SERVICE_TOKEN.

Required configuration:

    JWT_SECRET=
    VISION_SERVICE_TOKEN=

Optional configuration:

    GEMINI_API_KEY=
    GEMINI_MODEL=gemini-3.1-flash-lite

The default Gemini model is gemini-3.1-flash-lite.
Any override must be supported by the configured API key.

Remove or comment out GEMINI_MODEL to use the default.
Do not leave an empty GEMINI_MODEL assignment when enabling
Gemini, because an empty value overrides the Python default.

Leave GEMINI_API_KEY unset when using deterministic fallback
planning.

Never commit actual credentials or share authentication tokens.

## 7. Backend and Database Setup

Start Docker Desktop and run:

    docker compose up -d --build

Install database initialization dependencies:

    python3.11 -m pip install -r db/requirements.txt

Load Mumbai ward boundaries:

    python3.11 db/load_wards.py

This loads all 24 Mumbai administrative wards.
The loader supports repeated execution without deleting reports.

Optional demonstration data:

    python3.11 -m db.seed

The seed script generates 50 synthetic reports:
35 unresolved and 15 resolved.

Existing synthetic records prevent repeated seeding during
normal sequential execution.

Synthetic reports are demonstration data, not actual municipal
incident records.

### Existing Database Migrations

For databases created before authentication and forecast
persistence were introduced, apply the following migrations:

    docker compose exec -T db psql -v ON_ERROR_STOP=1 -U civic -d civic < db/auth_schema.sql

    docker compose exec -T db psql -v ON_ERROR_STOP=1 -U civic -d civic < db/forecast_schema.sql

Fresh database installations include these tables in schema.sql.

### Controller Account

Create a controller account interactively:

    docker compose exec api python -m services.api.create_controller

Use a password of at least 12 characters.

Citizen submissions are public.
Operations, report retrieval, resolution, statistics, forecasts
and Agent planning require controller authentication.

### Backend Health Check

    curl http://localhost:8000/health

Interactive API documentation:

    http://localhost:8000/docs

Protected endpoints require a valid controller JWT.

See AUTH_SETUP.md and CONTRACTS.md for additional details.

## 8. Vision Service

The Vision service detects three civic issue categories:

- Garbage
- Potholes
- Waterlogging

### Model Configuration

| Parameter | Value |
|---|---|
| Architecture | YOLO11n |
| Image size | 640 |
| Confidence threshold | 0.20 |
| Number of classes | 3 |

Severity is estimated from the detected bounding-box area
relative to the image area.

| Bounding-box area ratio | Severity |
|---|---|
| Below 0.05 | Low |
| 0.05 to 0.15 | Medium |
| Above 0.15 | High |

This is an image-based severity heuristic, not an engineering
assessment of physical damage.

### Model Weights

Obtain the trained best.pt file from the team model owner.

    mkdir -p models

Place the file at:

    models/best.pt

### Installation and Startup

In a separate terminal, from the repository root:

    python3.11 -m venv vision/.venv
    vision/.venv/bin/python -m pip install -r vision/requirements.txt

    cd vision
    .venv/bin/python -m uvicorn main:app --host 0.0.0.0 --port 8001

Binding to 0.0.0.0 allows the Docker-hosted backend to reach
the Vision service in the tested Docker Desktop configuration.

The backend uses:

    http://host.docker.internal:8001/detect

This URL can be overridden using VISION_URL.

Vision API documentation:

    http://localhost:8001/docs

POST /detect accepts an image multipart field named image
and requires a Bearer token matching VISION_SERVICE_TOKEN.

The highest-confidence supported detection is returned.

### Vision Smoke Testing

| Test image | Detection | Confidence |
|---|---|---:|
| Garbage | Garbage | 92.99% |
| Waterlogging | Waterlogging | 72.11% |
| Pothole 1 | Pothole | 84.92% |
| Pothole 2 | Pothole | 91.96% |
| Pothole 3 | Pothole | 67.32% |

All three supported classes were successfully demonstrated.

These values are individual detection confidence scores,
not overall model accuracy.

An additional mixed-issue image produced an inconclusive
classification result.

### Vision Dataset and Training

| Dataset split | Images | Percentage |
|---|---:|---:|
| Training | 1,875 | 50.15% |
| Validation | 1,115 | 29.82% |
| Testing | 749 | 20.03% |
| Total | 3,739 | 100% |

| Training parameter | Value |
|---|---|
| Architecture | YOLO11n |
| Configured epochs | 50 |
| Image size | 640 x 640 |
| Batch size | 16 |
| GPU | NVIDIA Tesla T4 |
| Environment | Google Colab |
| Workers | 2 |
| Early stopping patience | 15 |

Class mapping: 0 = garbage, 1 = pothole, 2 = waterlogging.

### Vision Model Evaluation

Reported test-set results from the model owner's notebook:

| Metric | Threshold 0.20 | Threshold 0.40 |
|---|---:|---:|
| Precision | 0.634 | 0.734 |
| Recall | 0.516 | 0.451 |
| F1 score | 0.569 | 0.559 |
| mAP@50 | 0.487 | 0.419 |
| mAP@50-95 | 0.307 | 0.278 |

The 0.20 confidence threshold was selected to favour recall
and reduce missed civic issues.

These are the model owner's recorded evaluation results.
The formal evaluation has not been independently reproduced
during integration.

Threshold selection using test-set results is a methodological
limitation. Future evaluation should select thresholds using
validation data and retain an untouched test set.

## 9. Air-Quality Forecasting

The forecasting service uses OpenAQ PM2.5 observations
and an LSTM model to generate ward-level predictions.

### Model Configuration

- Two LSTM layers with 64 hidden units
- Input window: 24 hourly observations
- Forecast horizon: 48 hourly predictions
- Adam optimiser with learning rate 0.001
- MAE loss
- Early stopping with patience 10
- Chronological training and testing split
- Trained model and scaler included in the repository

### Model Evaluation

| Evaluation | Persistence MAE | LSTM MAE | Error reduction |
|---|---:|---:|---:|
| Micro-average | 7.6273 | 5.9373 | 22.16% |
| Macro-average | 8.6916 | 6.7053 | 22.85% |

MAE is measured in PM2.5 concentration in micrograms per
cubic metre. Error reduction is not classification accuracy
or AQI prediction accuracy.

### Forecast API

Recent PM2.5 predictions:

    GET /forecast?ward_id=14&hours=48&metric=pm25

Recent PM2.5-based AQI predictions:

    GET /forecast?ward_id=14&hours=48&metric=aqi

Historical demonstration predictions:

    GET /forecast?ward_id=14&hours=48&source=historical

Default metric: pm25
Default source: recent

All forecast requests require a controller JWT.

AQI estimates use a rolling 24-hour PM2.5 average and
CPCB-based concentration breakpoints. The severe band
uses a project-specific approximation.

The output is a PM2.5 sub-index, not a complete
multi-pollutant AQI.

### Refreshing OpenAQ Observations

From the repository root:

    python3.11 -m pip install -r services/forecast/requirements-refresh.txt

Create the forecast environment file if it does not exist:

    cp services/forecast/.env.example services/forecast/.env

Set OPENAQ_API_KEY in that file.

Refresh observations and proxy mappings:

    python3.11 -m services.forecast.refresh_recent_data

Rebuild the forecasting service:

    docker compose up -d --build forecast

The refresh pipeline queries 45 known sensors, cleans
measurements, aggregates observations into ward-hourly
records, identifies continuous 24-hour input sequences,
and recalculates geographical proxy mappings.

Recent observations older than 24 hours are rejected.

### Forecast Provenance

The API exposes the following response headers:

- X-Ward-ID
- X-Source-Ward
- X-Proxy-Used
- X-Input-End
- X-Input-Age-Hours
- X-Future-Hours
- X-Forecast-Metric
- X-Forecast-Source

These identify the source ward, proxy usage, input freshness,
forecast metric and remaining future horizon.

### Persistent Forecast Storage

Run from the repository root:

    python3.11 -m services.forecast.backfill_predictions

Enter controller credentials when prompted.

Each complete backfill stores 1,152 records:
24 wards multiplied by 48 hourly predictions.

Each record contains PM2.5, its AQI sub-index, forecast
timestamp, input timestamp and source ward information.

Repeated backfills for the same input timestamps update
existing records without creating duplicates.

The forecasting API generates predictions on demand.
Stored predictions support historical analysis and auditing.

### Verified Forecast Results

- Forecast coverage: 24 of 24 wards using direct or proxy inputs.
- Predictions per complete snapshot: 1,152.
- Stored forecast records as of December 9: 4,608.
- December 18 tested snapshot: 14 direct wards and 10 proxy wards.
- December 9 tested snapshot: 1 direct ward and 23 proxy wards.
- December 8 tested snapshot: 13 direct wards and 11 proxy wards.
- Backfill duplicate prevention: verified.

Direct observation coverage varies with data availability.

The forecast horizon starts at the latest input observation,
not necessarily the current time.

## 10. Agent Service

The Agent retrieves unresolved reports, groups them by ward
and issue category, calculates priorities, and produces
municipal action recommendations.

Priority scoring considers:

- Issue severity
- Number of corroborating reports
- Environmental forecast conditions

Priority score calculation:

    severity_score + min(total_reports, 10) // 2 + aqi_boost

Severity scores are low = 1, medium = 2 and high = 3.

The AQI boost applies only to garbage and waterlogging.
Potholes receive no AQI-based priority adjustment.

Only forecast timestamps strictly later than the current
UTC time contribute to the peak AQI calculation.

AQI boost thresholds:

| Peak AQI | Boost |
|---|---:|
| 200 or below | 0 |
| Above 200 and up to 300 | 0.5 |
| Above 300 and up to 400 | 1.0 |
| Above 400 | 1.5 |

The Agent extracts forecast provenance from API response
headers, including source ward, proxy usage, forecast source
and input data age.

These details are included in deterministic justifications
when available.

If no future forecast readings are available, recommendations
can still be generated without an AQI-based adjustment.

Municipal action mapping:

| Issue | Responsible department |
|---|---|
| Garbage | Municipal sanitation |
| Pothole | Public Works Department |
| Waterlogging | Drainage response |

### Installation and Startup

In a separate terminal, from the repository root:

    python3.11 -m venv agent/.venv
    agent/.venv/bin/python -m pip install -r agent/requirements.txt

    cd agent
    .venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8003

Default service URLs:

    MAIN_API_URL=http://127.0.0.1:8000
    FORECAST_API_URL=http://127.0.0.1:8002

Agent API documentation:

    http://localhost:8003/docs

The POST /agent/plan endpoint requires a controller JWT.

### Gemini Integration

Gemini optionally enhances action descriptions and
justifications without replacing deterministic priority scores.

Configuration uses GEMINI_API_KEY and GEMINI_MODEL.

The default model is gemini-3.1-flash-lite.

Gemini enhances action descriptions and justifications while
preserving the original ward, issue and priority ranking.

Generated responses are validated for structure, recommendation
coverage, unique indices and configured text-length limits.

The Gemini prompt instructs the model to preserve forecast
provenance and distinguish predicted AQI from observations.
Semantic preservation is prompt-based rather than independently
enforced through programmatic validation.

The deterministic action plan remains available when Gemini
is unavailable, times out or returns an invalid response.

### Agent Implementation and Verification Status

The following corrections were implemented in commit c82d225:

- AQI prioritisation restricted to garbage and waterlogging.
- Elapsed forecast timestamps excluded from priority calculations.
- Proxy ward, forecast source and input data age disclosure.
- Default Gemini model updated to gemini-3.1-flash-lite.

The Agent owner reported successful independent Gemini
enhancement and deterministic fallback testing on December 10,
2026.

Code review of the corrections has been completed.
Integrated runtime verification was completed on December 10, 2026.

- Deterministic Agent integration returned HTTP 200 and 31 recommendations.
- All 27 AQI priority scoring test cases passed.
- All 7 controlled forecast filtering and provenance assertions passed.
- Direct and proxy forecast handling was verified.
- Gemini enhancement was independently verified using
  gemini-3.1-flash-lite.
- The enhanced Agent returned 31 recommendations in 12.36 seconds.
- The displayed top five priority rankings were preserved.
- Forecast values, input age and proxy distinctions were retained
  in the five inspected enhanced recommendations.
- The explicit recent forecast source label was omitted by Gemini
  in the inspected output, demonstrating a limitation of
  prompt-based semantic preservation.

The December 10 forecast refresh produced 10 direct forecast-ready
wards and 14 proxy wards, covering all 24 Mumbai wards.

As of December 10, the database contained 5,760 forecast records, including 1,152
records from the December 10 refresh and 4,608 previous records.

Deterministic fallback planning and frontend recommendation
rendering passed baseline integration testing before these
corrections.

## 11. Frontend

The frontend provides a public citizen portal and a protected
controller Operations dashboard.

Features include:

- Image upload and geolocation
- Civic report submission
- Interactive Mumbai ward map
- Report filtering
- PM2.5 forecast visualisation
- Municipal action recommendations
- Report resolution
- Ward-level response statistics
- Controller sign-in and sign-out

### Installation and Startup

In a separate terminal, from the repository root:

    cd frontend
    npm install
    VITE_USE_MOCKS=false npm run dev

Open:

    http://localhost:5173

Use frontend/.env.example as the configuration reference.

Mock mode must be disabled for integrated testing.

### Production Build

    npm run build

The production build completed successfully during
integration testing.

## 12. Integration Verification

| Integration check | Baseline result |
|---|---|
| Backend and database startup | Passed |
| Mumbai ward loading | Passed |
| Controller authentication | Passed |
| Protected endpoint authentication | Passed |
| Vision service authentication | Passed |
| Invalid image rejection | Passed |
| Three supported detection classes | Passed |
| Citizen submission and ward mapping | Passed |
| Duplicate report consolidation | Passed |
| PostgreSQL report persistence | Passed |
| Forecast generation | Passed |
| Forecast persistence | Passed |
| Controller dashboard | Passed |
| Forecast chart rendering | Passed |
| Deterministic Agent planning | Passed |
| Agent recommendation rendering | Passed |
| Report resolution | Passed |
| Resolution timestamp and response time | Passed |
| Controller logout | Passed |
| Frontend production build | Passed |
| Updated Agent implementation | Passed |
| Deterministic AQI scoring | 27/27 cases passed |
| Future forecast filtering and provenance | 7/7 assertions passed |
| Integrated Agent and Gemini verification | Passed |
| December 10 forecast database persistence | Passed |
| Final frontend refinements | Passed |
| December 18 forecast backfill | Passed (1,152 records) |
| Automatic response statistics refresh | Passed |
| Direct and proxy forecast disclosure | Passed |
| Future-only forecast display | Passed |

The complete citizen-to-controller report lifecycle was
successfully demonstrated during baseline integration.

### Final Acceptance — December 18, 2026

- Frontend lint and real-mode production build passed.
- Fresh OpenAQ data supported 14 direct and 10 proxy wards.
- Future-only forecast rendering and provenance disclosure passed.
- Citizen submission and controller resolution passed.
- PostgreSQL persistence of resolved report 56 was verified.
- Ward 14 open complaints changed from 0 to 1 and back to 0.
- Average response time automatically changed from 71.4 to 57.1 hours.
- AI Agent recommendations rendered successfully.
- Forecast backfill saved 1,152 records across all 24 wards.

Response-time changes reflect demonstration data, not measured
improvements in municipal performance.

Gemini enhancement was independently verified on December 10.
The December 18 acceptance test verified recommendation rendering,
not independent Gemini enhancement or semantic accuracy.

## 13. Security

- Passwords are stored using Argon2id hashing.
- Controller endpoints require signed JWTs.
- JWTs expire after 60 minutes.
- Vision requests require a separate service token.
- Database queries use parameterized SQL.
- Actual credentials and local environment files are excluded
  from Git.
- Logout clears the frontend session but does not revoke
  previously issued tokens.

This is a local academic prototype, not a production-hardened
municipal platform.

Production deployment requires HTTPS, rate limiting,
restricted network exposure, secure database credentials,
token lifecycle improvements and further security testing.

## 14. Known Limitations

- Synthetic reports are used for demonstration.
- Vision confidence is not equivalent to overall model accuracy.
- Image-based severity does not measure physical damage directly.
- Multiple civic issues in one image may produce ambiguous results.
- Geographical proxy forecasts are estimates rather than direct
  measurements from the requested ward.
- Direct observation coverage depends on sensor availability.
- PM2.5-based AQI is not a complete multi-pollutant AQI.
- The severe AQI band uses a project-specific approximation.
- Forecasts begin at the last observation, not the current time.
- Data refresh and forecast backfill are manually triggered.
- The sensor inventory remains fixed until metadata is updated.
- Agent priority scoring is a heuristic and has not been
  validated against real municipal response requirements.
- Gemini provenance preservation relies on prompt instructions.
- Gemini may omit explicit forecast source labels despite prompt
  instructions.
- Gemini API quota and billing limits have not been independently
  confirmed.
- Concurrent duplicate submission behaviour has not been
  comprehensively tested.

## 15. Repository and Supporting Documentation

Repository:

https://github.com/caspian-1901/civic-digital-twin

Supporting documentation:

- AUTH_SETUP.md: controller authentication and security setup
- CONTRACTS.md: API integration contracts
- frontend/README.md: frontend-specific documentation
- .env.example: root configuration template
- services/forecast/.env.example: OpenAQ configuration template
