# Controller Authentication Setup

## Local configuration

Create a local .env file using .env.example.
Generate two distinct random 64-character secrets
for JWT_SECRET and VISION_SERVICE_TOKEN.

Never commit or publicly share these secrets.

## Start backend

docker compose up -d --build

## Existing database migration

docker compose exec -T db psql -v ON_ERROR_STOP=1 -U civic -d civic < db/auth_schema.sql

## Create controller account

docker compose exec api python -m services.api.create_controller

Use a password of at least 12 characters.

## Start frontend

cd frontend
npm install
VITE_USE_MOCKS=false npm run dev

Open http://localhost:5173.

Citizen portal access is public.
Operations access requires controller login.

## Forecast backfill

From the repository root:

python3.11 -m services.forecast.backfill_predictions

Enter controller credentials when prompted.
Refresh stale observations and rebuild the
forecast service when necessary.

The latest tested snapshot used one directly
observed ward and 23 proxy wards.

## Service integration

Vision runs on port 8001.
Agent runs on port 8003.

Vision must use the same VISION_SERVICE_TOKEN
as the Main API.

Agent must use the same JWT_SECRET and
JWT validation contract as the backend.

## Security limitations

This is a local academic prototype.
JWTs expire after 60 minutes.
Logout clears the frontend session but does
not revoke previously issued tokens.

Production deployment requires HTTPS,
rate limiting and further security hardening.

Baseline Vision, Agent and frontend integration
testing has been completed successfully.

Controller authentication, protected endpoints,
citizen submission, report resolution and logout
have been verified.

Final Agent prioritisation corrections and successful
Gemini enhancement were verified on December 10, 2026.

Gemini credentials are stored in the ignored local .env file.
The default configured model is gemini-3.1-flash-lite.

Final frontend refinements passed integrated acceptance
testing on December 18, 2026.

Future-only forecast display, forecast provenance visibility
and automatic response-time statistics refresh were verified.
