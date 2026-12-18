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

The current forecast service returns PM2.5 concentration in micrograms per cubic metre, not AQI. The chart labels the measurement as PM2.5.

The chart filters out timestamps at or before the current time. It displays the source ward and proxy status from the `X-Source-Ward` and `X-Proxy-Used` response headers, plus the last observation time when available. The forecast service must expose these headers through CORS. Response-time statistics are fetched again after a report is resolved.

## Controller sign-in integration

The citizen portal remains public. The Operations navigation now opens a controller sign-in screen and only renders the dashboard for a session whose role is `controller`. The frontend expects `POST /auth/login` at the main API base URL with JSON `{ "email": "...", "password": "..." }`; it expects `{ "access_token": "...", "user": { "role": "controller" } }` in response. It sends the access token as a Bearer token for protected Main API, Forecast API, and Agent API calls, and clears the session and returns to sign-in when a protected call returns HTTP 401. The token is kept in `sessionStorage` until the tab closes or the controller signs out.

`POST /agent/plan` sends no request body; the Agent service fetches reports and forecast data itself.

This frontend flow is not a security boundary by itself. The backend must validate tokens and enforce controller authorization on report listing, resolution, statistics, forecast, and agent endpoints. Agree on the login response, token expiry, and error response with the backend team before relying on this in a deployed environment. For production, prefer a Secure, HttpOnly cookie session over a token exposed to browser JavaScript.

## Commands

- `npm run dev` starts the local development server.
- `npm run build` creates the production bundle.
- `npm run lint` runs Oxlint.
- `npm run preview` serves the production bundle locally.
