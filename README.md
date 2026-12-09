
# AI Digital Twin for Smart Cities

A closed-loop urban digital twin that combines citizen civic-issue reporting, computer vision, ward-level air-quality forecasting, and AI-assisted municipal action planning.

The platform is designed to help municipal authorities identify civic issues, understand their severity, monitor environmental conditions, and prioritise response actions.

## 1. Project Overview

The system consists of five main components:

- **Backend API:** Handles civic reports, authentication, and database operations.
- **Vision API:** Uses a trained YOLO11n model to detect garbage, potholes, and waterlogging from images.
- **Forecast API:** Provides ward-level air-quality forecasts.
- **Agent API:** Groups unresolved reports, calculates priorities, and generates municipal action plans.
- **Frontend:** Provides the user interface for interacting with the platform.

## 2. Team Responsibilities

| Person | Responsibility | Branch |
|---|---|---|
| 1 | Backend, database and forecasting | `feat/backend` |
| 2 | Vision and Agent services | `feat/models` |
| 3 | Frontend | `feat/frontend` |
| 4 | Documentation and QA | `docs/report` |

## 3. Technology Stack

- Python 3.11
- FastAPI
- YOLO11n / Ultralytics
- PyTorch
- PostgreSQL and PostGIS
- LSTM forecasting
- Google Gemini API
- JWT authentication
- Docker
- Git and GitHub

## 4. Service Architecture

| Component | Port | Purpose |
|---|---:|---|
| Backend API | 8000 | Civic reports and backend operations |
| Vision API | 8001 | Image-based civic issue detection |
| Forecast API | 8002 | Ward-level air-quality forecasting |
| Agent API | 8003 | Issue prioritisation and action planning |
| Frontend | 5173 | User interface |
| PostgreSQL | 5432 | Database |

## 5. Prerequisites

Install the following before running the project:

- Python 3.11
- Git
- Docker Desktop for the backend environment configured through Docker Compose
- YOLO model weights (`best.pt`)
- Google Gemini API key (optional)

**Important:** Python 3.11 is recommended because of PyTorch and Ultralytics package compatibility.

## 6. Project Structure

```text
civic-digital-twin/
├── agent/
│   ├── main.py
│   └── requirements.txt
├── vision/
│   ├── main.py
│   └── requirements.txt
├── models/
│   └── best.pt
├── frontend/
├── .env
├── .gitignore
├── CONTRACTS.md
└── README.md
```

The trained model weights are stored locally and are not committed to Git. Obtain `models/best.pt` separately before starting the Vision service.

## 7. Environment Configuration

Create a `.env` file in the project root.

The Vision and Agent services use the root `.env` file.

Configure the following variables:

```env
JWT_SECRET=your_shared_jwt_secret
VISION_SERVICE_TOKEN=your_vision_service_token
GEMINI_API_KEY=your_gemini_api_key
```

Optional:

```env
GEMINI_MODEL=gemini-3.8-flash
```

Environment variable descriptions:

- `JWT_SECRET`: Shared JWT signing secret used for authentication.
- `VISION_SERVICE_TOKEN`: Token used to authenticate requests to the Vision service.
- `GEMINI_API_KEY`: Enables Gemini-based action-plan enhancement.
- `GEMINI_MODEL`: Optional Gemini model override. The current Agent implementation defaults to `gemini-3.8-flash`.

The JWT secret and Vision service token must match the corresponding values used by the services communicating with them.

Never commit `.env` files or expose API credentials.

## 8. Python Environment Setup

Run the following commands from the repository root.

Create a virtual environment:

```powershell
py -3.11 -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

## 9. Vision Service

### Overview

The Vision service uses a trained YOLO11n object detection model to identify three categories of civic issues:

1. Garbage
2. Potholes
3. Waterlogging

### Model Configuration

| Parameter | Value |
|---|---|
| Model | YOLO11n |
| Image size | 640 |
| Confidence threshold | 0.20 |
| Number of classes | 3 |

The confidence threshold was selected based on evaluation results, with consideration for the precision-recall trade-off.

Severity is estimated using the detected bounding-box area relative to the image area:

| Bounding-box area ratio | Severity |
|---|---|
| Below 0.05 | Low |
| 0.05 to 0.15 | Medium |
| Above 0.15 | High |

### Install Dependencies

```powershell
python -m pip install -r vision/requirements.txt
```

### Model Weights

Ensure the following file exists:

```text
models/best.pt
```

### Start Vision API

From the repository root:

```powershell
python -m uvicorn vision.main:app --reload --host 127.0.0.1 --port 8001
```

### Verify Vision API

Open:

```text
http://127.0.0.1:8001/
```

Interactive API documentation:

```text
http://127.0.0.1:8001/docs
```

Detection endpoint:

```text
POST /detect
```

The detection endpoint requires a valid Bearer token matching `VISION_SERVICE_TOKEN`.

## 10. Agent Service

### Overview

The Agent service coordinates civic reports and environmental forecasts to generate prioritised municipal action recommendations.

Its main responsibilities include:

- Retrieving unresolved civic reports from the Backend API.
- Grouping reports by ward and issue category.
- Retrieving ward-level forecasts.
- Calculating priority scores.
- Generating municipal action recommendations.
- Using Gemini to enhance action descriptions and justifications when available.

### Priority Calculation

The current implementation considers:

- Issue severity.
- Number of reports.
- Forecast AQI.

The current AQI boost thresholds are:

| Peak AQI | Boost |
|---|---:|
| Above 200 | 0.5 |
| Above 300 | 1.0 |
| Above 400 | 1.5 |

The AQI boost and forecast handling are subject to further refinement during final integration.

### Municipal Action Mapping

The current deterministic action mapping includes:

| Issue | Responsible department |
|---|---|
| Garbage | Municipal sanitation |
| Pothole | Public Works Department (PWD) |
| Waterlogging | Drainage response |

### Install Dependencies

```powershell
python -m pip install -r agent/requirements.txt
```

### Service Dependencies

Before starting the Agent, ensure:

- Backend API is running on port 8000.
- Forecast API is running on port 8002.
- The root `.env` contains the correct `JWT_SECRET`.

Default service URLs:

```text
MAIN_API_URL=http://127.0.0.1:8000
FORECAST_API_URL=http://127.0.0.1:8002
```

These URLs can be overridden through environment variables.

### Start Agent API

From the repository root:

```powershell
python -m uvicorn agent.main:app --reload --host 127.0.0.1 --port 8003
```

### Verify Agent API

Open:

```text
http://127.0.0.1:8003/
```

Interactive API documentation:

```text
http://127.0.0.1:8003/docs
```

Action planning endpoint:

```text
POST /agent/plan
```

The endpoint requires a valid controller JWT Bearer token.

### Gemini Integration

The Agent supports Gemini-based enhancement of action descriptions and justifications.

Configuration:

- `GEMINI_API_KEY`
- `GEMINI_MODEL` (optional)

The current default model is `gemini-3.8-flash`.

The deterministic action plan is retained as a fallback if Gemini is unavailable, times out, or returns an invalid response.

Successful Gemini-generated recommendations should be independently verified during final integration.

## 11. Running the Services

Vision and Agent are started separately from the repository root.

Use separate terminals for local development:

| Terminal | Service |
|---|---|
| 1 | Backend API |
| 2 | Forecast API |
| 3 | Vision API |
| 4 | Agent API |
| 5 | Frontend |

Backend API, database, and Forecast API startup instructions should follow the backend team's integrated environment and Docker Compose configuration.

The Backend and Forecast services must be reachable before testing Agent integration.

## 12. Integration Verification

The following checks should be performed during final integration:

1. Backend API starts successfully.
2. Database connection is established.
3. Forecast API returns ward-level predictions.
4. Vision API starts and loads the trained model.
5. Vision detects supported civic issue categories.
6. Invalid image uploads are rejected.
7. Vision requests without valid authentication return HTTP 401.
8. Agent validates controller JWT authentication.
9. Agent retrieves unresolved reports from the Backend API.
10. Agent retrieves forecasts from the Forecast API.
11. Agent generates prioritised action plans.
12. AQI prioritisation is restricted to appropriate issue categories.
13. Only future forecast values are considered.
14. Forecast provenance is reflected in action-plan justifications.
15. Gemini-generated recommendations are independently verified.
16. Deterministic fallback is verified when Gemini is unavailable.
17. Frontend communicates correctly with the integrated services.

Full end-to-end integration should be verified collectively by the team.

## 13. Security Notes

- Never commit `.env` files.
- Never commit API keys, JWT secrets, or service tokens.
- Keep model weights available locally or share them through an approved team file-sharing method.
- Use matching authentication secrets across communicating services.
- Do not expose authentication tokens in screenshots, public repositories, or shared documentation.

## 14. Known Limitations and Integration Work

- The current Agent implementation uses deterministic fallback planning when Gemini enhancement is unavailable.
- The configured Gemini model and successful LLM-generated recommendations require final verification.
- AQI prioritisation and future-forecast filtering require further validation.
- Forecast provenance, including proxy-ward information, requires integration into Agent justifications.
- AQI forecasts should be interpreted according to the Forecast API's documented methodology.
- Full integration across Backend, Vision, Forecast, Agent, and Frontend requires team-level testing.

## 15. Repository

GitHub repository:

https://github.com/caspian-1901/civic-digital-twin
