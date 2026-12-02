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

