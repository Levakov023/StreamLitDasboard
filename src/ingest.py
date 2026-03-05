import csv
import json
from datetime import datetime
from typing import Any

from .config import EMPLOYEES_CSV, TELEMETRY_JSONL
from .db import get_connection, init_db


def load_employees() -> None:
    if not EMPLOYEES_CSV.exists():
        raise FileNotFoundError(f"employees.csv not found at {EMPLOYEES_CSV}")

    with get_connection() as conn, EMPLOYEES_CSV.open("r", newline="", encoding="utf-8") as f:
        init_db(conn)
        reader = csv.DictReader(f)
        rows = [
            (
                row.get("email"),
                row.get("full_name"),
                row.get("practice"),
                row.get("level"),
                row.get("location"),
            )
            for row in reader
        ]

        conn.executemany(
            """
            INSERT OR REPLACE INTO employees (email, full_name, practice, level, location)
            VALUES (?, ?, ?, ?, ?)
            """,
            rows,
        )
        conn.commit()


def parse_iso(ts: str | None) -> str | None:
    """Normalize timestamps to ISO 8601 strings if possible."""

    if not ts:
        return None
    try:
        # Many telemetry systems already emit ISO 8601 timestamps, so we just
        # try to parse and re-emit them in a consistent way.
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).isoformat()
    except Exception:
        return ts


def _get_message_dict(event: dict[str, Any]) -> dict[str, Any]:
    raw_message = event.get("message")
    if isinstance(raw_message, dict):
        return raw_message
    if isinstance(raw_message, str):
        try:
            return json.loads(raw_message)
        except Exception:
            return {}
    return {}


def extract_session_id(event: dict[str, Any]) -> str | None:
    message = _get_message_dict(event)
    attrs = message.get("attributes") or {}

    raw_resource = event.get("resource")
    resource: dict[str, Any] = raw_resource if isinstance(raw_resource, dict) else {}
    resource_attrs = resource.get("attributes") or {}

    return (
        attrs.get("session_id")
        or attrs.get("session.id")
        or attrs.get("sessionId")
        or resource_attrs.get("session_id")
        or resource_attrs.get("sessionId")
    )


def extract_user_email(event: dict[str, Any]) -> str | None:
    message = _get_message_dict(event)
    attrs = message.get("attributes") or {}

    raw_resource = event.get("resource")
    resource: dict[str, Any] = raw_resource if isinstance(raw_resource, dict) else {}
    resource_attrs = resource.get("attributes") or {}

    return (
        attrs.get("user_email")
        or attrs.get("user.email")
        or attrs.get("email")
        or resource_attrs.get("user_email")
        or resource_attrs.get("email")
    )


def extract_event_type(event: dict[str, Any]) -> str | None:
    message = _get_message_dict(event)
    body = message.get("body")
    attrs = message.get("attributes") or {}

    return attrs.get("event_type") or attrs.get("type") or body


def extract_token_counts(event: dict[str, Any]) -> tuple[int | None, int | None]:
    message = _get_message_dict(event)
    attrs = message.get("attributes") or {}

    input_tokens = attrs.get("input_tokens") or attrs.get("tokens_input")
    output_tokens = attrs.get("output_tokens") or attrs.get("tokens_output")

    def to_int(value: Any) -> int | None:
        try:
            return int(value)
        except Exception:
            return None

    return to_int(input_tokens), to_int(output_tokens)


def extract_latency_ms(event: dict[str, Any]) -> float | None:
    message = _get_message_dict(event)
    attrs = message.get("attributes") or {}
    latency = attrs.get("latency_ms") or attrs.get("latencyMillis")
    if latency is None:
        return None
    try:
        return float(latency)
    except Exception:
        return None


def load_telemetry(max_batches: int | None = None) -> None:
    """
    Stream through the JSONL telemetry file and populate sessions / events.

    `max_batches` is a small escape hatch for development; you can pass a low
    number when testing to avoid loading the whole dataset.
    """

    if not TELEMETRY_JSONL.exists():
        raise FileNotFoundError(f"telemetry_logs.jsonl not found at {TELEMETRY_JSONL}")

    with get_connection() as conn, TELEMETRY_JSONL.open("r", encoding="utf-8") as f:
        init_db(conn)
        cur = conn.cursor()

        batch_count = 0
        for line in f:
            line = line.strip()
            if not line:
                continue

            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue

            log_events = record.get("logEvents") or []
            for event in log_events:
                session_id = extract_session_id(event)
                user_email = extract_user_email(event)
                if not session_id or not user_email:
                    continue

                # Prefer the event timestamp from the message attributes, fall back
                # to the top-level timestamp if needed.
                message = _get_message_dict(event)
                attrs = message.get("attributes") or {}
                ts = parse_iso(attrs.get("event.timestamp"))
                event_type = extract_event_type(event)
                tokens_in, tokens_out = extract_token_counts(event)
                latency_ms = extract_latency_ms(event)

                # Upsert a minimal session record
                cur.execute(
                    """
                    INSERT INTO sessions (session_id, user_email, started_at, ended_at, total_tokens, total_requests)
                    VALUES (?, ?, ?, ?, ?, 1)
                    ON CONFLICT(session_id) DO UPDATE SET
                        user_email = excluded.user_email,
                        started_at = MIN(COALESCE(sessions.started_at, excluded.started_at), COALESCE(excluded.started_at, sessions.started_at)),
                        ended_at = MAX(COALESCE(sessions.ended_at, excluded.ended_at), COALESCE(excluded.ended_at, sessions.ended_at)),
                        total_tokens = COALESCE(sessions.total_tokens, 0) + COALESCE(excluded.total_tokens, 0),
                        total_requests = sessions.total_requests + 1
                    """,
                    (
                        session_id,
                        user_email,
                        ts,
                        ts,
                        (tokens_in or 0) + (tokens_out or 0),
                    ),
                )

                # Insert individual event
                cur.execute(
                    """
                    INSERT INTO events (
                        session_id, ts, event_type,
                        tokens_input, tokens_output, latency_ms, raw_message
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        session_id,
                        ts,
                        event_type,
                        tokens_in,
                        tokens_out,
                        latency_ms,
                        json.dumps(event, ensure_ascii=False),
                    ),
                )

            batch_count += 1
            if max_batches is not None and batch_count >= max_batches:
                break

        conn.commit()


def main() -> None:
    load_employees()
    # For local testing you can pass a small `max_batches` value, e.g. 100.
    load_telemetry()


if __name__ == "__main__":
    main()

