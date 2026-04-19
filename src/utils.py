import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

DATA_DIR = Path("data")
RESUME_DIR = DATA_DIR / "resumes"
JD_DIR = DATA_DIR / "job_descriptions"
OUTPUT_DIR = DATA_DIR / "outputs"

DEFAULT_TOP_K = 20
DEFAULT_SUMMARY_TOP_N = 10


def ensure_directories() -> None:
    """Create expected data directories if they do not exist."""
    for directory in (RESUME_DIR, JD_DIR, OUTPUT_DIR):
        directory.mkdir(parents=True, exist_ok=True)


def get_env(name: str, default: str = "") -> str:
    """Read an environment variable with a safe default."""
    value = os.getenv(name)
    return value if value is not None else default


def safe_clip_text(text: str, limit: int) -> str:
    """Trim text to a character limit while preserving readability."""
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0] + " ..."
