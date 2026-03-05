# Claude Code Telemetry Analytics

Minimal end-to-end analytics project for the Provectus internship assignment.

It ingests synthetic Claude Code telemetry and employee data into a local SQLite
database and exposes usage insights via a small Streamlit dashboard and a
FastAPI metrics API. It also includes a simple Holt–Winters-based forecast
for future token usage.

## Project layout

- `given/` – dataset and generator script provided with the assignment
- `src/`
  - `config.py` – paths and simple configuration
  - `db.py` – SQLite connection and schema creation
  - `ingest.py` – load `employees.csv` and telemetry JSONL into SQLite
  - `analytics.py` – analytics queries, statistics, and forecasting helpers
  - `dashboard.py` – Streamlit app using the analytics helpers
  - `api.py` – FastAPI service exposing key metrics as JSON

## Setup

Create and activate a virtual environment (optional but recommended), then:

```bash
pip install -r requirements.txt
```

## Ingest data

By default the code expects the generated data in `given/output` and creates a
SQLite database file named `telemetry.db` in the project root.

From the project root:

```bash
python -m src.ingest
```

This will:

- Create the SQLite schema (if it does not exist yet)
- Load `employees.csv` into an `employees` table
- Stream through the `telemetry_logs.jsonl` file and upsert sessions / events

## Run the dashboard

From the project root:

```bash
streamlit run src/dashboard.py
```

The app exposes a few views:

- Token usage over time (day / hour)
- Token usage with a Holt–Winters forecast
- Token usage by practice / level
- Peak usage by hour of day
- Breakdown of “code generation–like” events by type
- Session token usage statistics (global and by practice)

## Run the metrics API

An optional FastAPI service exposes the same metrics programmatically.

From the project root:

```bash
uvicorn src.api:app --reload
```

Example endpoints:

- `GET /health`
- `GET /metrics/token-usage-over-time?granularity=day`
- `GET /metrics/token-usage-by-practice`
- `GET /metrics/token-usage-forecast?horizon_days=7`

## LLM usage (high level)

This project was built in an AI-first way, using an AI coding assistant
throughout the process for:

- Proposing the minimal project structure and file layout
- Drafting ingestion logic for the telemetry JSONL and employees CSV
- Designing the SQLite schema and analytics queries
- Implementing the Streamlit dashboard and FastAPI endpoints
- Adding simple forecasting (linear, then Holt–Winters) and statistics
- Drafting and refining documentation, including this README and the
  accompanying presentation outline

I iterated on the prompts and always validated the generated code by:

- Running ingestion and checking SQLite table counts and sample rows
- Exercising each dashboard view and API endpoint locally
- Inspecting edge cases in the telemetry format before hardening parsers

For a more detailed prompt log, see `LLM_USAGE.md`.

