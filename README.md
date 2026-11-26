# Smart Mobility Backend

FastAPI modular-monolith backend for the React frontend. The package mirrors the
database domains while keeping HTTP, business, and persistence concerns separate.

## Layout

- `app/api/routes` — REST endpoints and transport concerns.
- `app/schemas` — Pydantic request/response contracts.
- `app/services` — use-case rules and module workflows; services depend on repositories only through `UnitOfWork`.
- `app/repositories` — SQLAlchemy data-access helpers.
- `app/models` — ORM mapping for the supplied SQLite schema.
- `app/core` — configuration, security, utilities, and exceptions.
- `app/database.py` — engine, sessions, and SQLite foreign-key setup.
- `tests` — API and service tests.

## Run

Use Python 3.11+. The demo uses a local SQLite file. PostgreSQL is part of the full system design.

1. Create and activate a virtual environment from the project root:

   **macOS / Linux (`bash` / `zsh`):**

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

   **Windows (PowerShell):**

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

   > On Windows, if `python` is not on `PATH`, use `py -3` instead. If PowerShell blocks activation scripts, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or use Command Prompt (`.venv\Scripts\activate.bat`) or Git Bash (`source .venv/Scripts/activate`).

2. Install dependencies, seed the demo database, and start the server (same on all platforms once `.venv` is activated):

   ```bash
   python -m pip install -e ".[test]"
   python -m app.demo seed
   python -m uvicorn app.main:app --reload
   ```

API documentation is available at `http://localhost:8000/docs`.

Demo accounts are `anh@demo.example` and `bao@demo.example` (students), and `nam@demo.example` (operator). All use the password `gogreen-demo`.

For a repeatable demo, copy `.env.example` to `.env` (`cp .env.example .env` on macOS/Linux/PowerShell/Git Bash, or `copy .env.example .env` in Windows Command Prompt) and set `DEMO_CLOCK_UTC` before seeding and starting the server.

For wall-clock demos, set `DEMO_TELEMETRY_SECONDS=60` in `.env` and restart the server. The existing operational worker republishes simulated battery readings for the seeded fleet; without a telemetry source, readings expire after 5 minutes and students cannot rent those vehicles. Set it to `0` when testing stale readings. Fixed-clock demos do not generate telemetry.

## Run the three-minute showcase

Use two terminals opened at the `CNPM` workspace root. These commands assume the backend and frontend dependencies have been installed as described above and in the frontend README.

**Terminal 1 — Backend (macOS/Linux).** Remove or comment out `DEMO_CLOCK_UTC` in `Smart-Mobility-Hub-Backend/.env` if it is set, so the demo uses the real clock.

```bash
cd Smart-Mobility-Hub-Backend
source .venv/bin/activate
export ENVIRONMENT=development
export DATABASE_URL=sqlite:///./showcase.db
unset DEMO_CLOCK_UTC
export DEMO_TELEMETRY_SECONDS=60
export DEMO_CHARGING_DURATION_SECONDS=10
export OPERATIONAL_TICK_SECONDS=1
python -m app.demo seed-showcase && python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173). Use `nam@gmail.com` for the operator and `anh@gmail.com` or `bao@gmail.com` for students. All three local demo accounts use `12345678`. Use a private browser window for one role if you want both roles signed in.

The seed command creates or reuses `showcase.db`. The showcase has five hubs, including Dormitory B with 20 parking spaces, 12 charging points, and 12 shared vehicles. For a clean rehearsal, point `DATABASE_URL` at a new SQLite file.

With `DEMO_CHARGING_DURATION_SECONDS=10`, the 10-second interval begins when the operator presses **Start charging**. The scheduled start window and parking requirements still use the regular charging policy. Set the student's target to 100% to show a full battery when the operational worker completes the session on its next tick. Set the override to `0` to use the regular duration.

Run `python -m pytest -q` inside the activated virtual environment for tests. See the [OpenAPI contract](docs/openapi.json).
