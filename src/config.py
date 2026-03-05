from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Location of the provided data
GIVEN_DIR = PROJECT_ROOT / "given"
OUTPUT_DIR = GIVEN_DIR / "output"

EMPLOYEES_CSV = OUTPUT_DIR / "employees.csv"
TELEMETRY_JSONL = OUTPUT_DIR / "telemetry_logs.jsonl"

# SQLite database file
DB_PATH = PROJECT_ROOT / "telemetry.db"


def as_str(path: Path) -> str:
    """Convenience helper so sqlite / Streamlit get plain strings."""

    return str(path)

