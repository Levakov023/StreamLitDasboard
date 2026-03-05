# LLM Usage Log

This project was implemented in an AI-first way using an AI coding assistant
throughout. This document briefly describes how the assistant was used and how
the generated code was validated.

## Tools used

- Conversational LLM assistant (ChatGPT / Claude-like)
- Local Python tooling (SQLite, Streamlit, FastAPI, statsmodels)

## Workflow and key prompts

### 1. Understanding the assignment and proposing an architecture

**Goal:** Translate the PDF assignment into a concrete, minimal project plan.

- Prompt examples:
  - “Here is the internship assignment PDF. Summarize the requirements and
    propose a small but clean architecture in Python using SQLite and
    Streamlit.”
  - “I want to keep the project structure as small and human-like as possible,
    no over-engineering. Suggest a minimal file layout.”

**Outcome:**

- Assistant suggested a lean `src/` layout with:
  - `config.py`, `db.py`, `ingest.py`, `analytics.py`, `dashboard.py`
  - SQLite as the storage engine
  - Streamlit for the dashboard

### 2. Data ingestion and schema design

**Goal:** Ingest `employees.csv` and `telemetry_logs.jsonl` efficiently and
normalize them into SQLite tables.

- Prompt examples:
  - “Given `employees.csv` and a large telemetry JSONL file, design a simple
    SQLite schema to support token usage analytics by user, practice, and time.”
  - “The telemetry file is ~500MB; please write ingestion code that streams it
    line by line and does not load everything into memory.”
  - “Here is the structure of a sample telemetry event. Help me robustly
    extract session id, user email, timestamps, and token counts.”

**Validation:**

- Ran the ingestion script against the real dataset.
- Queried SQLite directly to check:
  - Table existence and row counts for `employees`, `sessions`, `events`.
  - Date coverage across the full 60-day span.
  - Sample rows for a few sessions and events.

### 3. Analytics and dashboard views

**Goal:** Implement analytics queries and an interactive dashboard for the main
insights requested in the assignment.

- Prompt examples:
  - “Write small helper functions that return token usage by day/hour, by
    practice, by level, and peak usage hours from the SQLite schema.”
  - “Create a simple Streamlit dashboard with a sidebar to switch between views
    (time series, by practice, by level, peak hours, event breakdown).”

**Validation:**

- Started Streamlit locally and verified each view:
  - Time-series plots showed 60 days of data.
  - Practice/level charts matched expectations from the employee table.
  - Peak hours and event-type breakdowns were non-empty and sensible.

### 4. Optional enhancements: forecasting and statistics

**Goal:** Add lightweight predictive analytics and more advanced statistical
analysis to go beyond the bare minimum requirements.

- Prompt examples:
  - “Implement a simple daily token forecast using a linear trend, then replace
    it with a Holt–Winters exponential smoothing model using statsmodels.”
  - “Add a view that shows global and per-practice statistics for tokens per
    session (mean, median, p90).”

**Validation:**

- Verified that:
  - Forecast curves looked reasonable and reacted to horizon changes.
  - Session statistics (mean/median/p90) matched spot checks from raw queries.

### 5. API access

**Goal:** Expose the same metrics programmatically through a small FastAPI
service.

- Prompt examples:
  - “Create a FastAPI app that exposes read-only endpoints for the existing
    analytics helpers (time series, by practice/level, peak hours, events,
    forecast).”

**Validation:**

- Ran `uvicorn src.api:app --reload` and tested endpoints such as:
  - `/health`
  - `/metrics/token-usage-over-time?granularity=day`
  - `/metrics/token-usage-forecast?horizon_days=7`

### 6. Documentation and presentation

**Goal:** Produce clear written artifacts for reviewers (README and slide
content).

- Prompt examples:
  - “Update the README to describe the final architecture, features, and how to
    run both the dashboard and API.”
  - “Draft a short `presentation.md` with 3–5 slide bullets summarizing the
    story the data tells and how the system works.”

**Validation:**

- Manually edited and shortened text where needed.
- Ensured all commands and file paths in the docs matched the actual project.

