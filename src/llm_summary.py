from __future__ import annotations

from typing import Any

from openai import OpenAI

from .utils import get_env, safe_clip_text

SYSTEM_PROMPT = (
    "You are a senior technical recruiter. "
    "Given a resume text and a job description, write a concise 3-sentence candidate summary covering: "
    "(1) strongest relevant qualifications, "
    "(2) key skill gaps vs the JD, "
    "(3) hiring recommendation (Strong/Moderate/Weak/Pass). "
    "Be direct, factual, and unbiased."
)


def _build_client() -> OpenAI:
    api_key = get_env("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY is not configured")
    return OpenAI(api_key=api_key)


def generate_summary(resume_text: str, jd_text: str, candidate_name: str) -> str:
    """Generate one concise candidate summary with OpenAI Chat Completions."""
    client = _build_client()

    prompt = (
        f"Candidate: {candidate_name}\n\n"
        f"JOB DESCRIPTION:\n{safe_clip_text(jd_text, 1500)}\n\n"
        f"RESUME:\n{safe_clip_text(resume_text, 2500)}\n\n"
        "Write your 3-sentence assessment:"
    )

    response = client.chat.completions.create(
        model=get_env("OPENAI_MODEL", "gpt-4o-mini"),
        temperature=0.3,
        max_tokens=220,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    )
    return (response.choices[0].message.content or "").strip()


def _is_api_capacity_error(exc: Exception) -> bool:
    message = str(exc).lower()
    keywords = [
        "insufficient_quota",
        "exceeded your current quota",
        "error code: 429",
        "rate limit",
        "rate_limit",
    ]
    return any(token in message for token in keywords)


def _recommendation_from_score(score: float) -> str:
    if score >= 75:
        return "Strong"
    if score >= 50:
        return "Moderate"
    if score >= 25:
        return "Weak"
    return "Pass"


def _fallback_summary(row: Any) -> str:
    """Create a deterministic 3-sentence recruiter summary when LLM is unavailable."""
    name = str(row.get("name", "Candidate"))
    years = float(row.get("years_experience", 0.0) or 0.0)
    keyword_pct = float(row.get("keyword_score", 0.0) or 0.0) * 100
    semantic_pct = float(row.get("semantic_score", 0.0) or 0.0) * 100
    final_score = float(row.get("final_score", 0.0) or 0.0)

    recommendation = _recommendation_from_score(final_score)

    line_1 = (
        f"Fallback summary: {name} shows approximately {years:.1f} years of experience with "
        f"{keyword_pct:.0f}% keyword alignment to the JD and {semantic_pct:.0f}% semantic similarity."
    )
    line_2 = (
        "Potential gaps likely remain in role-specific depth and direct project evidence, "
        "so interview validation should focus on hands-on outcomes and architecture decisions."
    )
    line_3 = (
        f"Hiring recommendation: {recommendation} based on the current composite score of {final_score:.1f}."
    )
    return f"{line_1} {line_2} {line_3}"


def batch_summarise(df, jd_text: str, top_n: int = 20, use_llm: bool = True) -> list[str]:
    """Generate summaries for top-N candidates; return placeholders on failures."""
    summaries: list[str] = []

    for _, row in df.head(top_n).iterrows():
        if not use_llm:
            summary = _fallback_summary(row)
        else:
            try:
                summary = generate_summary(str(row["raw_text"]), jd_text, str(row["name"]))
            except Exception as exc:  # noqa: BLE001
                summary = _fallback_summary(row)
        summaries.append(summary)

    return summaries


def count_fallback_summaries(df) -> int:
    """Count rows where local fallback summaries were used."""
    if "llm_summary" not in df.columns:
        return 0
    return int(df["llm_summary"].fillna("").astype(str).str.startswith("Fallback summary:").sum())


def enrich_with_summaries(df, jd_text: str, top_n: int = 10, use_llm: bool = True):
    """Attach generated summaries to dataframe copy without mutating caller data."""
    if df.empty or top_n <= 0:
        return df.copy()

    enriched = df.copy()
    summaries = batch_summarise(enriched, jd_text, top_n=top_n, use_llm=use_llm)
    for idx, summary in enumerate(summaries):
        enriched.at[idx, "llm_summary"] = summary
    return enriched
