from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List

import numpy as np
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from .db import get_connection, yield_rows


@dataclass
class SeriesPoint:
    label: str
    value: float


@dataclass
class ForecastPoint:
    label: str
    actual: float | None
    forecast: float | None


def token_usage_over_time(granularity: str = "day") -> List[SeriesPoint]:
    """
    Aggregate token usage by date or hour.

    granularity: "day" or "hour"
    """

    if granularity not in {"day", "hour"}:
        raise ValueError("granularity must be 'day' or 'hour'")

    time_expr = (
        "substr(started_at, 1, 10)" if granularity == "day" else "substr(started_at, 12, 2)"
    )

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            f"""
            SELECT
                {time_expr} AS bucket,
                SUM(COALESCE(total_tokens, 0)) AS tokens
            FROM sessions
            WHERE started_at IS NOT NULL
            GROUP BY bucket
            ORDER BY bucket
            """
        )
        return [SeriesPoint(label=row["bucket"], value=row["tokens"]) for row in yield_rows(cur)]


def token_usage_with_naive_forecast(
    history_days: int = 60, horizon_days: int = 7
) -> List[ForecastPoint]:
    """
    Predictive analytics using Holt-Winters exponential smoothing.

    - Take daily token totals over the available history (up to `history_days`).
    - Fit an additive level+trend model.
    - Forecast the next `horizon_days` using that model.
    """

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT
                substr(started_at, 1, 10) AS day,
                SUM(COALESCE(total_tokens, 0)) AS tokens
            FROM sessions
            WHERE started_at IS NOT NULL
            GROUP BY day
            ORDER BY day
            """
        )
        rows = [row for row in yield_rows(cur)]

    if not rows:
        return []

    # Keep only the most recent `history_days` days.
    rows = rows[-history_days:]

    ys = np.array([float(row["tokens"]) for row in rows], dtype=float)

    # Fit Holt-Winters additive trend model. If anything goes wrong, fall back to
    # a flat mean.
    try:
        model = ExponentialSmoothing(ys, trend="add", seasonal=None)
        fitted = model.fit(optimized=True)
        fitted_values = fitted.fittedvalues
        forecast_values = fitted.forecast(horizon_days)
    except Exception:
        mean_val = float(ys.mean()) if len(ys) else 0.0
        fitted_values = np.full_like(ys, mean_val)
        forecast_values = np.full(horizon_days, mean_val)

    history: List[ForecastPoint] = []
    for i, row in enumerate(rows):
        history.append(
            ForecastPoint(
                label=row["day"],
                actual=float(row["tokens"]),
                forecast=float(max(fitted_values[i], 0.0)),
            )
        )
    from datetime import datetime, timedelta

    last_day = rows[-1]["day"]
    start_date = datetime.fromisoformat(last_day)
    forecast_points: List[ForecastPoint] = []
    for i in range(1, horizon_days + 1):
        d = (start_date + timedelta(days=i)).date().isoformat()
        y_hat = max(float(forecast_values[i - 1]), 0.0)
        forecast_points.append(ForecastPoint(label=d, actual=None, forecast=float(y_hat)))

    return history + forecast_points


def session_token_statistics() -> dict:
    """
    Basic distribution statistics for total tokens per session.
    Returns global stats plus a breakdown by practice.
    """

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT
                s.total_tokens AS tokens,
                e.practice AS practice
            FROM sessions s
            LEFT JOIN employees e ON e.email = s.user_email
            WHERE s.total_tokens IS NOT NULL
            """
        )
        rows = [row for row in yield_rows(cur)]

    if not rows:
        return {
            "global": {},
            "by_practice": [],
        }

    tokens = np.array([row["tokens"] for row in rows], dtype=float)
    practices = {}
    for row in rows:
        practice = row["practice"] or "Unknown"
        practices.setdefault(practice, []).append(float(row["tokens"]))

    def stats_for(values: list[float]) -> dict:
        arr = np.array(values, dtype=float)
        return {
            "count": int(arr.size),
            "mean": float(arr.mean()),
            "median": float(np.median(arr)),
            "p90": float(np.percentile(arr, 90)),
        }

    global_stats = stats_for(tokens.tolist())
    by_practice = [
        {"practice": name, **stats_for(vals)} for name, vals in sorted(practices.items())
    ]

    return {
        "global": global_stats,
        "by_practice": by_practice,
    }


def token_usage_by_practice() -> List[SeriesPoint]:
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT
                e.practice AS label,
                SUM(COALESCE(s.total_tokens, 0)) AS tokens
            FROM sessions s
            JOIN employees e ON e.email = s.user_email
            GROUP BY e.practice
            ORDER BY tokens DESC
            """
        )
        return [SeriesPoint(label=row["label"], value=row["tokens"]) for row in yield_rows(cur)]


def token_usage_by_level() -> List[SeriesPoint]:
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT
                e.level AS label,
                SUM(COALESCE(s.total_tokens, 0)) AS tokens
            FROM sessions s
            JOIN employees e ON e.email = s.user_email
            GROUP BY e.level
            ORDER BY label
            """
        )
        return [SeriesPoint(label=row["label"], value=row["tokens"]) for row in yield_rows(cur)]


def peak_usage_hours() -> List[SeriesPoint]:
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT
                substr(started_at, 12, 2) AS hour,
                COUNT(*) AS sessions_count
            FROM sessions
            WHERE started_at IS NOT NULL
            GROUP BY hour
            ORDER BY hour
            """
        )
        return [SeriesPoint(label=row["hour"], value=row["sessions_count"]) for row in yield_rows(cur)]


def code_generation_event_breakdown() -> List[SeriesPoint]:
    """
    Very lightweight proxy for "code generation behaviours".
    We group by event_type and return the top handful of types.
    """

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT
                COALESCE(event_type, 'unknown') AS label,
                COUNT(*) AS count
            FROM events
            GROUP BY label
            ORDER BY count DESC
            LIMIT 10
            """
        )
        return [SeriesPoint(label=row["label"], value=row["count"]) for row in yield_rows(cur)]

