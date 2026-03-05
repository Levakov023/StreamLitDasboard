from fastapi import FastAPI

from src import analytics

app = FastAPI(title="Claude Code Telemetry API")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/metrics/token-usage-over-time")
def get_token_usage_over_time(granularity: str = "day") -> list[dict]:
    points = analytics.token_usage_over_time(granularity=granularity)
    return [{"label": p.label, "tokens": p.value} for p in points]


@app.get("/metrics/token-usage-by-practice")
def get_token_usage_by_practice() -> list[dict]:
    points = analytics.token_usage_by_practice()
    return [{"practice": p.label, "tokens": p.value} for p in points]


@app.get("/metrics/token-usage-by-level")
def get_token_usage_by_level() -> list[dict]:
    points = analytics.token_usage_by_level()
    return [{"level": p.label, "tokens": p.value} for p in points]


@app.get("/metrics/peak-usage-hours")
def get_peak_usage_hours() -> list[dict]:
    points = analytics.peak_usage_hours()
    return [{"hour": p.label, "sessions": p.value} for p in points]


@app.get("/metrics/code-generation-events")
def get_code_generation_events() -> list[dict]:
    points = analytics.code_generation_event_breakdown()
    return [{"event_type": p.label, "count": p.value} for p in points]


@app.get("/metrics/token-usage-forecast")
def get_token_usage_forecast(horizon_days: int = 7) -> list[dict]:
    points = analytics.token_usage_with_naive_forecast(horizon_days=horizon_days)
    return [
        {"date": p.label, "actual": p.actual, "forecast": p.forecast}
        for p in points
    ]

