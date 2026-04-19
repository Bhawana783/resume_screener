from pathlib import Path
from typing import Any

import requests

from .utils import RESUME_DIR, get_env

LINKEDIN_ACCESS_TOKEN = get_env("LINKEDIN_ACCESS_TOKEN")
SUPPORTED_RESUME_TYPES = {".pdf", ".docx"}


def load_resumes_from_folder(folder: Path = RESUME_DIR) -> list[dict[str, str]]:
    """Load all PDF/DOCX resume files from a folder."""
    if not folder.exists():
        return []

    resumes: list[dict[str, str]] = []
    for file_path in sorted(folder.iterdir()):
        if file_path.is_file() and file_path.suffix.lower() in SUPPORTED_RESUME_TYPES:
            resumes.append(
                {
                    "file_path": str(file_path),
                    "name": file_path.stem,
                    "source": "upload",
                }
            )
    return resumes


def fetch_linkedin_profile(profile_url: str | None = None) -> dict[str, Any]:
    """
    Fetch basic profile metadata via the LinkedIn API.

    Notes:
    - This endpoint returns profile tied to the provided OAuth token.
    - The profile_url argument is kept for API compatibility and future use.
    """
    if not LINKEDIN_ACCESS_TOKEN:
        raise ValueError("LINKEDIN_ACCESS_TOKEN is not set in environment variables")

    headers = {"Authorization": f"Bearer {LINKEDIN_ACCESS_TOKEN}"}
    fields = "id,firstName,lastName,headline,summary"
    url = f"https://api.linkedin.com/v2/me?projection=({fields})"

    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()
    data = response.json()

    first_name = data.get("firstName", {}).get("localized", {}).get("en_US", "")
    last_name = data.get("lastName", {}).get("localized", {}).get("en_US", "")

    return {
        "name": f"{first_name} {last_name}".strip() or "Unknown",
        "headline": data.get("headline", {}).get("localized", {}).get("en_US", ""),
        "summary": data.get("summary", {}).get("localized", {}).get("en_US", ""),
        "source": "linkedin",
        "raw": data,
        "profile_url": profile_url or "",
    }


def load_job_description(jd_path: str) -> str:
    """Load a job description text file from disk."""
    with open(jd_path, "r", encoding="utf-8") as file:
        return file.read()
