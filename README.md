# Civic Digital Twin

An AI-powered civic issue monitoring and prioritisation system designed to help municipal authorities identify, analyse, and respond to urban infrastructure and environmental issues.

The system combines computer vision, citizen reports, ward-level forecasting, and an AI-assisted action-planning agent to support data-driven civic decision-making.

## 1. Project Overview

Civic Digital Twin aims to improve the monitoring and management of civic issues through an integrated system that:

- Detects garbage, potholes, and waterlogging from uploaded images.
- Processes and groups citizen-submitted civic reports.
- Uses ward-level forecast data to support issue prioritisation.
- Generates actionable recommendations for municipal authorities.
- Provides a foundation for monitoring civic conditions across municipal wards.

## 2. Team Responsibilities

| Team Member | Responsibility |
|---|---|
| Person 1 | Backend, database, and Forecast API |
| Person 2 | Computer Vision and AI Agent |
| Person 3 | Frontend development and integration |
| Person 4 | Documentation, testing, and quality assurance |

## 3. Technology Stack

| Component | Technologies |
|---|---|
| Backend API | Python, FastAPI |
| Database | PostgreSQL |
| Computer Vision | YOLO11n, Ultralytics, PyTorch |
| AI Agent | Python, FastAPI, Google Gemini API |
| Forecasting | Forecast API, ward-level forecast data |
| Authentication | JWT (HS256), Bearer token authentication |
| Frontend | React, Vite |
| Containerisation | Docker, Docker Compose |

## 4. System Architecture

The project is divided into independently running services.

| Service | Port | Responsibility |
|---|---:|---|
| Backend API | 8000 | Main API, database operations, and report management |
| Vision API | 8001 | Image-based civic issue detection |
| Forecast API | 8002 | Ward-level forecast data |
| Agent API | 8003 | Issue prioritisation and action-plan generation |
| Frontend | 5173 | User interface |

### General Workflow

1. A citizen submits a civic issue report with an image and relevant details.
2. The Vision service analyses the image and identifies possible civic issues.
3. The Backend stores and manages the submitted reports.
4. The Forecast service provides ward-level forecast information.
5. The Agent groups reports, calculates priority scores, and generates municipal action recommendations.
6. The frontend presents relevant information to users.

## 5. Prerequisites

Install the following before running the project:

- Python 3.11
- Git
- Docker Desktop
- Node.js and npm (for the frontend)
- Google Gemini API key (for AI-assisted action-plan enhancement)

Python 3.11 is recommended for compatibility with the project's machine-learning dependencies.

## 6. Repository Structure

```text
civic-digital-twin/
│
├── agent/
│   ├── main.py
│   └── requirements.txt
│
├── vision/
│   ├── main.py
│   └── requirements.txt
│
├── models/
│   └── best.pt
│
├── README.md
├── CONTRACTS.md
└── .env.example
```

The `models/best.pt` file contains the trained Vision model weights. Model weights are kept locally and are not committed to Git.

The integrated backend, database, and Forecast API setup is maintained separately by the backend team.

## 7. Environment Configuration

Create a `.env` file in the project root.

Configure the following variables:

```env
JWT_SECRET=your_shared_jwt_secret
VISION_SERVICE_TOKEN=your_vision_service_token
GEMINI_API_KEY=your_gemini_api_key
```

Optional Gemini model override:

```env
GEMINI_MODEL=gemini-3.1-flash-lite
```

### Environment Variables

| Variable | Purpose |
|---|---|
| `JWT_SECRET` | Shared secret used for JWT authentication |
| `VISION_SERVICE_TOKEN` | Authenticates requests to the Vision service |
| `GEMINI_API_KEY` | Authenticates requests to the Google Gemini API |
| `GEMINI_MODEL` | Optional Gemini model override |

The Agent defaults to `gemini-3.1-flash-lite` when `GEMINI_MODEL` is not specified.

**Security:**
- Never commit `.env` files or API keys to Git.
- Keep JWT secrets and service tokens consistent with the integrated backend configuration.
- Do not expose API keys in source code, logs, or documentation.
- Use `.env.example` for documenting required environment variables without including actual credentials.

## 8. Python Environment Setup

From the project root, create a virtual environment:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

Upgrade pip:

```powershell
python -m pip install --upgrade pip
```

## 9. Computer Vision Service

### Overview

The Vision service uses a trained YOLO11n object-detection model to identify three categories of civic issues:

| Class ID | Detected Class |
|---:|---|
| 0 | Garbage |
| 1 | Pothole |
| 2 | Waterlogging |

The service accepts uploaded images and returns detection results, including the predicted class, confidence, and severity information.

### Model Configuration

| Parameter | Value |
|---|---|
| Model | YOLO11n |
| Image size | 640 × 640 |
| Confidence threshold | 0.20 |
| Number of classes | 3 |
| Framework | Ultralytics YOLO |
| Training environment | Google Colab |
| GPU used | NVIDIA Tesla T4 |

The trained model weights are stored locally at:

```text
models/best.pt
```

### Dataset Distribution

The model was trained and evaluated using the following dataset splits:

| Dataset Split | Images | Percentage |
|---|---:|---:|
| Training | 1,875 | 50.15% |
| Validation | 1,115 | 29.82% |
| Testing | 749 | 20.03% |
| **Total** | **3,739** | **100%** |

Dataset configuration:

```yaml
train: ../train/images
val: ../valid/images
test: ../test/images

nc: 3
names:
  - garbage
  - pothole
  - waterlogging
```

### Training Configuration

| Parameter | Value |
|---|---|
| Model architecture | YOLO11n |
| Epochs | 50 |
| Image size | 640 |
| Batch size | 16 |
| Device | GPU (Tesla T4) |
| Workers | 2 |
| Early stopping patience | 15 |
| Plot generation | Enabled |

### Model Evaluation

The model was evaluated on the test split using two confidence thresholds.

The following values are the recorded test-set threshold comparison from the training notebook.

| Metric | Confidence 0.20 | Confidence 0.40 |
|---|---:|---:|
| Precision | 0.634 | 0.734 |
| Recall | 0.516 | 0.451 |
| F1 Score | 0.569 | 0.559 |
| mAP@50 | 0.487 | 0.419 |
| mAP@50–95 | 0.307 | 0.278 |

### Confidence Threshold Selection

A confidence threshold of **0.20** was selected for the Vision service.

The comparison showed:

- Higher recall at 0.20, helping identify more potential civic issues.
- Higher F1 score at 0.20.
- Higher recorded mAP values at 0.20.
- Higher precision at 0.40, but with lower recall.

The 0.20 threshold was selected to favour issue detection and reduce missed potential civic problems.

### Severity Classification

The Vision service uses the detected bounding-box area relative to the image area to estimate severity.

| Area Ratio | Severity |
|---|---|
| Below 0.05 | Low |
| 0.05–0.15 | Medium |
| Above 0.15 | High |

Severity is based on the detected object's relative image area and should be interpreted as an approximate visual indicator.

### Running the Vision Service

Install dependencies:

```powershell
python -m pip install -r vision/requirements.txt
```

Start the service:

```powershell
python -m uvicorn vision.main:app --reload --host 127.0.0.1 --port 8001
```

The Vision API will be available at:

```text
http://127.0.0.1:8001
```

Interactive API documentation:

```text
http://127.0.0.1:8001/docs
```

The `/detect` endpoint requires a valid Bearer token through `VISION_SERVICE_TOKEN`.

## 10. AI Agent Service

### Overview

The Agent service analyses civic reports and forecast information to generate prioritised municipal action plans.

It combines:

- Issue severity
- Number of corroborating reports
- Ward-level forecast information
- AQI-based environmental priority adjustments
- Deterministic action mapping
- Optional Gemini-powered recommendation enhancement

### Issue-to-Department Mapping

| Civic Issue | Responsible Department |
|---|---|
| Garbage | Sanitation |
| Pothole | Public Works Department (PWD) |
| Waterlogging | Drainage |

### Priority Calculation

The Agent calculates priority using issue severity, corroborating reports, and relevant forecast information.

Severity scores:

| Severity | Score |
|---|---:|
| Low | 1 |
| Medium | 2 |
| High | 3 |

The Agent also considers the number of corroborating reports when determining issue priority.

### AQI-Based Priority Adjustment

Forecast AQI is used as an additional priority signal for environmentally relevant civic issues.

The AQI boost is applied only to:

- Garbage
- Waterlogging

Potholes do not receive an AQI boost.

The configured AQI adjustments are:

| Forecast AQI | Priority Boost |
|---|---:|
| 200 or below | 0 |
| Above 200 and up to 300 | 0.5 |
| Above 300 and up to 400 | 1.0 |
| Above 400 | 1.5 |

Only future forecast readings are considered when calculating peak AQI.

Past or elapsed forecast timestamps are excluded from this calculation.

### Forecast Provenance and Reliability

The Agent retrieves forecast metadata from the Forecast API response headers.

The metadata includes:

- Requested ward ID
- Source ward ID
- Whether a proxy ward was used
- Forecast input end time
- Input data age in hours
- Available future forecast hours
- Forecast metric
- Forecast source

When available, this information is reflected in the generated action-plan justification.

If a proxy ward is used, the Agent explicitly identifies the source ward rather than presenting the forecast as direct data from the requested ward.

Forecast AQI is treated as predicted information, not as an observed AQI measurement.

Input-data age and forecast-source information are retained to provide context about the reliability and origin of the forecast.

If future forecast information is unavailable, the Agent can continue generating recommendations without a forecast-based AQI adjustment.

### Deterministic Action Generation

The Agent uses predefined issue-to-department mappings to generate baseline recommendations.

This deterministic approach ensures that an action plan can still be generated when the Gemini service is unavailable.

### Gemini Integration

The Agent uses Google's Gemini API to enhance action descriptions and justifications.

Default model:

```text
gemini-3.1-flash-lite
```

Gemini is used to improve the wording and clarity of recommendations while preserving the original:

- Ward
- Issue category
- Priority ranking

The Agent validates Gemini responses before accepting them.

Validation includes checking the recommendation structure, ensuring that each input recommendation is represented exactly once, and verifying that the generated action and justification are valid and within the configured length limits.

If Gemini is unavailable, times out, or returns an invalid response, the Agent retains the deterministic action plan.

The Gemini connection and successful recommendation enhancement were tested independently on 10 December 2026.

### Running the Agent Service

Install dependencies:

```powershell
python -m pip install -r agent/requirements.txt
```

Start the service:

```powershell
python -m uvicorn agent.main:app --reload --host 127.0.0.1 --port 8003
```

The Agent API will be available at:

```text
http://127.0.0.1:8003
```

Interactive API documentation:

```text
http://127.0.0.1:8003/docs
```

The Agent uses JWT authentication to validate requests from the integrated backend.

## 11. Backend and Forecast Integration

The backend team maintains the main API, database, and Forecast API integration.

The backend and Forecast API are configured to run through Docker Compose in the integrated backend project.

The Agent communicates with the Backend API to retrieve unresolved reports and with the Forecast API to retrieve ward-level forecast information.

The Forecast API supports ward-level forecasts and may use a proxy ward when direct forecast data for the requested ward is unavailable.

Forecast metadata is communicated through response headers and incorporated into the Agent's action-plan justifications.

Refer to `CONTRACTS.md` and the backend integration documentation for the current API contracts and configuration.

## 12. Authentication and Security

The project uses separate authentication mechanisms for service communication.

| Mechanism | Purpose |
|---|---|
| JWT (HS256) | Authenticates requests to protected backend and Agent endpoints |
| Vision service token | Protects the Vision `/detect` endpoint |
| Gemini API key | Authenticates requests to Google's Gemini API |

Security considerations:

- JWT secrets must be shared consistently across integrated services.
- Vision service requests must include a valid Bearer token.
- Gemini API keys must be stored in environment variables.
- Secrets must never be committed to the repository.
- The `.env` file must remain excluded through `.gitignore`.

## 13. Integration and Verification

The following checks have been performed during development.

| Component / Check | Status |
|---|---|
| YOLO11n model training | Completed |
| Vision model evaluation | Completed |
| Vision API implementation | Completed |
| Vision service token validation | Tested |
| Invalid image upload handling | Tested |
| Agent priority calculation | Tested |
| Future-only AQI filtering | Tested |
| AQI boost restricted to garbage and waterlogging | Tested |
| Forecast proxy-ward disclosure | Tested |
| Forecast source and input-age disclosure | Tested |
| Gemini API connection | Tested |
| Actual Gemini recommendation enhancement | Tested |
| Deterministic fallback implementation | Implemented |
| Full integrated end-to-end testing | Pending final integration |

The Vision and Agent services have been developed and tested independently. Final integrated testing must verify the complete workflow across the Backend, Vision, Forecast, Agent, and Frontend services.

## 14. Known Limitations and Future Improvements

The following areas remain relevant for further development:

- Improve the Vision model's detection accuracy through additional training data and model evaluation.
- Expand the civic issue categories supported by the detection service.
- Improve severity estimation beyond bounding-box area ratios.
- Validate priority scoring against real municipal response requirements.
- Continue testing forecast reliability, proxy-ward selection, and missing forecast scenarios.
- Perform full end-to-end testing with the integrated backend and frontend.
- Improve monitoring, logging, and error handling across services.

## 15. Project Objective

The Civic Digital Twin project demonstrates how computer vision, forecasting, and AI-assisted decision-making can be combined to support smarter civic infrastructure management.

By identifying civic issues, analysing their severity, incorporating relevant environmental forecasts, and generating actionable recommendations, the system aims to help municipal authorities make more informed and timely decisions.