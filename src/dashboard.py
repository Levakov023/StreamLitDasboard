import sys
from pathlib import Path

import streamlit as st
import pandas as pd

# Allow running this file with `streamlit run src/dashboard.py` by making the
# project root importable and treating `src` as a package.
CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from src import analytics


st.set_page_config(page_title="Claude Code Telemetry", layout="wide")

st.title("Claude Code Telemetry Analytics")
st.caption("Minimal dashboard for Provectus internship assignment")


@st.cache_data
def as_dataframe(points: list[analytics.SeriesPoint], name: str) -> pd.DataFrame:
    return pd.DataFrame({"label": [p.label for p in points], name: [p.value for p in points]})


st.sidebar.header("Views")
view = st.sidebar.radio(
    "Choose a view",
    [
        "Token usage over time",
        "Token usage with forecast",
        "Token usage by practice",
        "Token usage by level",
        "Peak usage hours",
        "Code generation events",
        "Usage statistics",
    ],
)


if view == "Token usage over time":
    granularity = st.radio("Granularity", ["day", "hour"], horizontal=True)
    points = analytics.token_usage_over_time(granularity=granularity)
    df = as_dataframe(points, "tokens")
    st.subheader(f"Token usage by {granularity}")
    st.line_chart(df.set_index("label"))

elif view == "Token usage with forecast":
    horizon = st.slider("Forecast horizon (days)", min_value=3, max_value=14, value=7)
    points = analytics.token_usage_with_naive_forecast(horizon_days=horizon)
    if not points:
        st.info("No data available yet.")
    else:
        df = pd.DataFrame(
            {
                "date": [p.label for p in points],
                "actual": [p.actual for p in points],
                "forecast": [p.forecast for p in points],
            }
        ).set_index("date")
        st.subheader("Daily tokens with trend-based forecast")
        st.line_chart(df)

elif view == "Token usage by practice":
    points = analytics.token_usage_by_practice()
    df = as_dataframe(points, "tokens")
    st.subheader("Token usage by practice")
    st.bar_chart(df.set_index("label"))

elif view == "Token usage by level":
    points = analytics.token_usage_by_level()
    df = as_dataframe(points, "tokens")
    st.subheader("Token usage by level")
    st.bar_chart(df.set_index("label"))

elif view == "Peak usage hours":
    points = analytics.peak_usage_hours()
    df = as_dataframe(points, "sessions")
    st.subheader("Sessions by hour of day")
    st.bar_chart(df.set_index("label"))

elif view == "Code generation events":
    points = analytics.code_generation_event_breakdown()
    df = as_dataframe(points, "count")
    st.subheader("Event type breakdown (top 10)")
    st.bar_chart(df.set_index("label"))

elif view == "Usage statistics":
    stats = analytics.session_token_statistics()
    if not stats.get("global"):
        st.info("No data available yet.")
    else:
        st.subheader("Global session token statistics")
        g = stats["global"]
        cols = st.columns(4)
        cols[0].metric("Sessions", f"{g['count']}")
        cols[1].metric("Mean tokens / session", f"{g['mean']:.0f}")
        cols[2].metric("Median tokens / session", f"{g['median']:.0f}")
        cols[3].metric("P90 tokens / session", f"{g['p90']:.0f}")

        st.subheader("By practice")
        by_practice = pd.DataFrame(stats["by_practice"])
        st.dataframe(by_practice.set_index("practice"))

