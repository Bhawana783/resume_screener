from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from src.ingest import fetch_linkedin_profile, load_resumes_from_folder
from src.llm_summary import count_fallback_summaries, enrich_with_summaries
from src.processor import build_dataframe
from src.rag_engine import retrieve_top_k
from src.scorer import add_tier_labels, compute_final_scores
from src.utils import DEFAULT_SUMMARY_TOP_N, DEFAULT_TOP_K, OUTPUT_DIR, RESUME_DIR, ensure_directories

st.set_page_config(page_title="Resume Screener", layout="wide")


def _inject_styles() -> None:
    st.markdown(
        """
        <style>
            :root {
                --brand-ink: #13293d;
                --brand-accent: #006494;
                --brand-sand: #f6f3ec;
                --brand-mint: #d7f2e3;
                --brand-gold: #f5b700;
            }

            .stApp {
                background: radial-gradient(1400px 600px at 0% 0%, #ffffff 0%, var(--brand-sand) 100%);
            }

            .hero {
                border: 1px solid rgba(19, 41, 61, 0.1);
                border-radius: 18px;
                padding: 1.25rem 1.4rem;
                background: linear-gradient(120deg, #ffffff 0%, #f2f9ff 100%);
                box-shadow: 0 10px 28px rgba(19, 41, 61, 0.07);
                margin-bottom: 1rem;
            }

            .hero h1 {
                color: var(--brand-ink);
                letter-spacing: 0.02em;
                margin: 0;
            }

            .hero p {
                color: #25465f;
                margin: 0.4rem 0 0;
            }

            .stButton > button {
                border-radius: 999px;
                border: 0;
                background: linear-gradient(90deg, var(--brand-accent), #1b9aaa);
                color: white;
                font-weight: 600;
            }

            @media (max-width: 900px) {
                .hero {
                    padding: 1rem;
                    border-radius: 14px;
                }
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _save_uploaded_resumes(uploaded_files: list) -> int:
    saved = 0
    for upload in uploaded_files:
        file_ext = Path(upload.name).suffix.lower()
        if file_ext not in {".pdf", ".docx"}:
            continue
        target = RESUME_DIR / upload.name
        with open(target, "wb") as file:
            file.write(upload.getbuffer())
        saved += 1
    return saved


def _load_jd_text(uploaded_jd_file, jd_text_input: str) -> str:
    if uploaded_jd_file is not None:
        return uploaded_jd_file.read().decode("utf-8")
    return jd_text_input.strip()


def _render_metrics(top_df: pd.DataFrame, resume_count: int) -> None:
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Resumes processed", f"{resume_count}")
    col2.metric("Strong matches", f"{(top_df['tier'] == 'Strong Match').sum()}")
    col3.metric("Average score", f"{top_df['final_score'].mean():.1f}")
    col4.metric("Top score", f"{top_df['final_score'].max():.1f}")


def _render_top_table(top_df: pd.DataFrame) -> None:
    st.subheader("Ranked shortlist")
    display_cols = [
        "rank",
        "name",
        "tier",
        "final_score",
        "years_experience",
        "semantic_score",
        "keyword_score",
        "llm_summary",
    ]
    display_cols = [col for col in display_cols if col in top_df.columns]
    st.dataframe(top_df[display_cols], use_container_width=True, hide_index=True)


def main() -> None:
    ensure_directories()
    _inject_styles()

    st.markdown(
        """
        <section class="hero">
            <h1>Resume Screener and JD-Match Scoring</h1>
            <p>Ingest resumes, rank by semantic and rule-based fit, then generate recruiter-ready summaries.</p>
        </section>
        """,
        unsafe_allow_html=True,
    )

    with st.sidebar:
        st.header("Pipeline Controls")
        uploaded_jd_file = st.file_uploader("Upload Job Description (.txt)", type=["txt"])
        jd_text_input = st.text_area("Or paste Job Description text", height=180)
        resume_folder = st.text_input("Resume folder path", str(RESUME_DIR))
        uploaded_resumes = st.file_uploader(
            "Upload resumes (.pdf/.docx)",
            type=["pdf", "docx"],
            accept_multiple_files=True,
        )
        top_k = st.slider("Top K candidates for semantic retrieval", 5, 100, DEFAULT_TOP_K)
        generate_ai_summaries = st.checkbox(
            "Generate LLM summaries (top N)",
            value=True,
        )
        force_offline_summaries = st.checkbox(
            "Force offline summaries (no OpenAI calls)",
            value=False,
            help="Use deterministic local summaries only, useful for demos and quota-free runs.",
        )
        top_n_summaries = st.slider("Summary count", 1, 30, DEFAULT_SUMMARY_TOP_N)

        st.markdown("---")
        st.caption("Optional: fetch profile linked to your LinkedIn API token")
        linkedin_url = st.text_input("LinkedIn profile URL (optional)")
        fetch_linkedin = st.button("Fetch LinkedIn profile preview")

        run_pipeline = st.button("Run Resume Screening", use_container_width=True)

    if fetch_linkedin:
        try:
            profile = fetch_linkedin_profile(linkedin_url or None)
            st.success("LinkedIn profile fetched successfully")
            st.json({k: v for k, v in profile.items() if k != "raw"})
        except Exception as exc:  # noqa: BLE001
            st.warning(f"LinkedIn fetch unavailable: {exc}")

    if not run_pipeline:
        st.info("Upload or paste a JD, add resumes, then click Run Resume Screening.")
        return

    jd_text = _load_jd_text(uploaded_jd_file, jd_text_input)
    if not jd_text:
        st.error("Provide a job description by upload or text input.")
        return

    if uploaded_resumes:
        saved_count = _save_uploaded_resumes(uploaded_resumes)
        st.toast(f"Saved {saved_count} uploaded resumes", icon="✅")

    resumes = load_resumes_from_folder(Path(resume_folder))
    if not resumes:
        st.error("No resume files found. Add PDF/DOCX files and try again.")
        return

    with st.spinner(f"Processing {len(resumes)} resumes..."):
        df = build_dataframe(resumes, jd_text)

        if df.empty:
            st.error("No candidate data could be created from resumes.")
            return

        top_df = retrieve_top_k(df, jd_text, k=top_k)
        top_df = compute_final_scores(top_df)
        top_df = add_tier_labels(top_df)

    if generate_ai_summaries:
        with st.spinner("Generating LLM summaries..."):
            top_df = enrich_with_summaries(
                top_df,
                jd_text,
                top_n=top_n_summaries,
                use_llm=not force_offline_summaries,
            )
        fallback_count = count_fallback_summaries(top_df)
        if force_offline_summaries:
            st.info(
                f"Offline summary mode is enabled. Generated {fallback_count} local fallback summaries."
            )
        elif fallback_count > 0:
            st.warning(
                f"OpenAI summaries were unavailable for {fallback_count} candidates "
                "(quota/rate limit/key issue). Local fallback summaries were used instead."
            )

    _render_metrics(top_df, resume_count=len(resumes))

    st.subheader("Score breakdown")
    chart_df = top_df[
        ["name", "semantic_score", "keyword_score", "experience_score", "education_score"]
    ].head(20)
    st.bar_chart(chart_df.set_index("name"), use_container_width=True)

    _render_top_table(top_df)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / "shortlist.csv"
    top_df.to_csv(output_path, index=False)

    st.download_button(
        "Download ranked shortlist CSV",
        data=top_df.to_csv(index=False),
        file_name="shortlist.csv",
        mime="text/csv",
        use_container_width=True,
    )
    st.caption(f"Saved latest shortlist to {output_path}")


if __name__ == "__main__":
    main()
