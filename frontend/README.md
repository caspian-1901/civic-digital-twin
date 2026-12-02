# Civic Digital Twin frontend

## Run locally

```sh
npm install
npm run dev
```

The app uses sample data by default, so the citizen reporting form and officer dashboard are usable without backend services. To call the local services described in the repository's `CONTRACTS.md`, create a `.env.local` file:

```dotenv
VITE_USE_MOCKS=false
VITE_API_BASE_URL=http://localhost:8000
VITE_FORECAST_BASE_URL=http://localhost:8002
VITE_AGENT_BASE_URL=http://localhost:8003
```

The vision service is not called directly by the browser: `POST /reports` is expected to accept the image and coordinates and run detection as part of submission. Confirm this flow with the backend team. All services must allow browser CORS requests from the Vite origin (`http://localhost:5173`).

`CONTRACTS.md` does not currently define the JSON request body for `POST /agent/plan`. The frontend currently sends `{ reports }`; agree on that request shape with the service owner before turning off mock mode for agent plans.

The current forecast service returns PM2.5 concentration in micrograms per cubic metre, not AQI. The chart labels the measurement as PM2.5.

## Commands

- `npm run dev` starts the local development server.
- `npm run build` creates the production bundle.
- `npm run lint` runs Oxlint.
- `npm run preview` serves the production bundle locally.
