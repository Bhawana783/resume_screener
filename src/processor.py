import re

import numpy as np
import pandas as pd

from .parser import extract_text

SKILL_KEYWORDS = [
    "python",
    "sql",
    "machine learning",
    "deep learning",
    "tensorflow",
    "pytorch",
    "nlp",
    "pandas",
    "numpy",
    "docker",
    "aws",
    "api",
    "llm",
    "langchain",
    "scikit-learn",
    "java",
    "react",
    "fastapi",
]


def parse_years_experience(text: str) -> float:
    """Heuristically extract years of experience from text."""
    matches = re.findall(r"(\d+)\+?\s*years?", text.lower())
    return float(max(map(int, matches))) if matches else 0.0


def extract_education_score(text: str) -> float:
    """Score highest detected education level on a 0-1 scale."""
    text_lower = text.lower()
    if "phd" in text_lower or "doctorate" in text_lower:
        return 1.0
    if "master" in text_lower or "msc" in text_lower or "mba" in text_lower:
        return 0.8
    if "bachelor" in text_lower or "b.tech" in text_lower or "b.e" in text_lower:
        return 0.6
    if "diploma" in text_lower:
        return 0.4
    return 0.2


def keyword_match_score(resume_text: str, jd_text: str) -> float:
    """Compute fraction of JD keywords present in the resume."""
    resume_lower = resume_text.lower()
    jd_lower = jd_text.lower()

    jd_keywords = [keyword for keyword in SKILL_KEYWORDS if keyword in jd_lower]
    if not jd_keywords:
        return 0.0

    hits = np.array([1.0 if keyword in resume_lower else 0.0 for keyword in jd_keywords])
    return float(np.mean(hits))


def build_dataframe(resume_files: list[dict[str, str]], jd_text: str) -> pd.DataFrame:
    """Build candidate features DataFrame from all resume files."""
    rows: list[dict[str, str | float]] = []

    for item in resume_files:
        try:
            raw_text = extract_text(item["file_path"])
        except Exception as exc:  # noqa: BLE001
            raw_text = f"[PARSE_ERROR] {exc}"

        rows.append(
            {
                "name": item["name"],
                "source": item["source"],
                "raw_text": raw_text,
                "years_experience": parse_years_experience(raw_text),
                "education_score": extract_education_score(raw_text),
                "keyword_score": keyword_match_score(raw_text, jd_text),
            }
        )

    if not rows:
        return pd.DataFrame(
            columns=[
                "name",
                "source",
                "raw_text",
                "years_experience",
                "education_score",
                "keyword_score",
                "experience_score",
            ]
        )

    df = pd.DataFrame(rows)
    max_exp = float(df["years_experience"].max()) if not df.empty else 1.0
    max_exp = max(max_exp, 1.0)
    df["experience_score"] = df["years_experience"].to_numpy(dtype=float) / max_exp

    return df
