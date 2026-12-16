# High-Level Design (HLD)

## 1. Document Summary

| Item | Description |
|---|---|
| Product | Resume Screener and JD-Match Scoring Pipeline |
| Interface | Python Streamlit web application |
| Runtime | Python 3.11 container |
| Primary data sources | PDF/DOCX resume files and pasted or uploaded `.txt` job descriptions |
| Optional integrations | OpenAI Chat Completions and LinkedIn profile API |
| Output | Ranked candidate shortlist as an in-app table, chart, and CSV |

## 2. Purpose and Scope

The system allows recruiters or hiring reviewers to provide a job description and a set of resumes, convert them into comparable candidate features, rank them by fit, and optionally generate concise AI-assisted summaries. It is intended as a screening and prioritization aid, not as an autonomous hiring decision system.

## 3. Architectural Style

The application uses a modular monolith:

- Streamlit is the presentation layer and application controller.
- Python modules implement ingestion, parsing, feature extraction, retrieval, scoring, summarization, and configuration.
- A local filesystem acts as the data store.
- Sentence Transformers and, optionally, FAISS provide semantic retrieval.
- OpenAI provides optional candidate summaries.
- LinkedIn is an optional external profile preview integration.

```text
Recruiter
   |
   v
Streamlit UI (app.py)
   |
   +--> Resume ingestion --> PDF/DOCX parser
   |                              |
   |                              v
   +--> JD text input --------> Feature processor
                                      |
                      +---------------+----------------+
                      |                                |
                      v                                v
               Sentence embeddings                Rule-based features
                      |                         (years, education, keywords)
                      v                                |
               FAISS or cosine retrieval             |
                      +---------------+---------------+
                                      v
                               Composite scoring
                                      |
                                      v
                      Ranked shortlist + optional summaries
                                      |
                                      v
                         Streamlit table/chart/CSV
```

## 4. Component Overview

| Component | Responsibility |
|---|---|
| `app.py` | UI, control flow, uploaded-file persistence, metrics, chart, shortlist display, and CSV download |
| `src/ingest.py` | Discovers local PDF/DOCX resumes and fetches an optional LinkedIn profile preview |
| `src/parser.py` | Extracts text from PDF and DOCX files |
| `src/processor.py` | Builds candidate records and rule-based experience, education, and keyword features |
| `src/embedder.py` | Lazily loads `all-MiniLM-L6-v2` and produces normalized embeddings |
| `src/rag_engine.py` | Retrieves the top-K resumes using FAISS or sklearn cosine similarity |
| `src/scorer.py` | Normalizes score dimensions, applies weights, ranks candidates, and adds tiers |
| `src/llm_summary.py` | Generates bounded LLM summaries or deterministic offline fallbacks |
| `src/utils.py` | Environment loading, directory creation, constants, and text clipping |

## 5. End-to-End Processing Flow

1. The application creates `data/resumes`, `data/job_descriptions`, and `data/outputs` if needed.
2. The recruiter uploads or pastes a job description and supplies resumes.
3. Uploaded resume files are saved in `data/resumes`.
4. The ingestion module finds all supported files in the selected folder.
5. Text extraction succeeds independently for each resume.
6. The processor creates experience, education, keyword, and raw-text fields.
7. Resume and JD text are embedded together.
8. The semantic retrieval stage selects the configured Top-K candidates.
9. The scoring stage combines semantic, keyword, experience, and education scores.
10. Candidates are ranked and assigned a match tier.
11. The optional summary stage enriches the top-N candidates.
12. The final DataFrame is displayed and saved as `data/outputs/shortlist.csv`.

## 6. Scoring Architecture

The implemented model uses four weighted dimensions:

| Dimension | Weight | Source |
|---:|---:|---|
| Semantic similarity | 45% | Sentence embedding cosine/FAISS similarity |
| Keyword overlap | 25% | Fraction of configured JD skill keywords found in the resume |
| Experience | 20% | Extracted years divided by the maximum extracted years in the current result set |
| Education | 10% | Highest detected education level |

For a candidate vector, the final score is:

`100 * (semantic * 0.45 + keyword * 0.25 + experience * 0.20 + education * 0.10)`

Values in the final calculation are normalized by candidate set. Tier thresholds are:

- Strong: 75–100
- Moderate: 50–74.99
- Weak: 25–49.99
- Not Suitable: below 25

## 7. Data Model

The system uses an in-memory pandas `DataFrame`; it does not maintain a relational database.

Important columns include:

- `name`, `source`, `raw_text`
- `years_experience`, `education_score`, `keyword_score`, `experience_score`
- `semantic_score`, `final_score`, `rank`, `tier`
- `llm_summary`

The persistent artifact is `data/outputs/shortlist.csv`. Uploaded resumes are persistent files under `data/resumes`.

## 8. External Interfaces

### 8.1 OpenAI

- Endpoint: OpenAI Chat Completions through the Python SDK.
- Default model: `gpt-4o-mini`.
- Limit: the top-N user-selected candidates only.
- Resilience: any summary failure uses a deterministic local fallback.

### 8.2 LinkedIn

- Uses the LinkedIn OAuth bearer token in `LINKEDIN_ACCESS_TOKEN`.
- Requests basic profile metadata.
- The UI exposes the integration as an optional preview and does not add LinkedIn data to the resume ranking pipeline.

## 9. Deployment Architecture

The repository supports:

- Streamlit Community or platform deployment.
- Docker deployment on port 8501.
- Azure App Service for Containers through GitHub Actions.
- A container build workflow on pushes and pull requests.
- Heroku-style deployment through `Procfile`.

```text
GitHub
  |
  +--> docker-build.yml -> Docker image build validation
  |
  +--> azure-deploy.yml -> Azure Container Registry -> Azure Web App
                                                     |
                                                     v
                                              Streamlit Container
                                           port 8501 / $PORT
                                                     |
                                                     v
                                              Recruiter Browser
```

## 10. Non-Functional Requirements

| Area | Design |
|---|---|
| Availability | The app remains usable if FAISS, OpenAI, or LinkedIn is unavailable. |
| Scalability | Suitable for a small-to-medium local batch. No distributed queue or persistent database exists. |
| Performance | Embeddings are loaded once at module scope and reused. Summary calls are limited to Top-N candidates. |
| Usability | Streamlit sidebar controls, metric cards, chart, table, and CSV download. |
| Security | API keys are supplied through environment variables and upload size is limited to 200 MB in Streamlit config. |
| Maintainability | Pipeline stages are separated into small modules with stable DataFrame contracts. |
| Observability | Streamlit success, warning, error, and spinner states; no structured application logging or metrics currently exist. |

## 11. Reliability and Failure Handling

- Unsupported resume types are excluded.
- Individual PDF/DOCX parse failures become a candidate with `[PARSE_ERROR]` text.
- FAISS unavailable falls back to sklearn cosine similarity.
- Missing OpenAI configuration or quota/rate-limit failures fall back to local summaries.
- No resumes or no JD stops the pipeline with a user-facing error.
- External LinkedIn failure is shown as a warning and does not block screening.

## 12. Security and Privacy

- Secrets must not be committed to source control.
- Resume and JD content is processed locally in the application process and may be sent to OpenAI only for summary generation.
- OpenAI receives clipped resume and JD text for each selected candidate.
- Local files and generated CSVs should be treated as sensitive candidate data.
- Production should add authentication and authorization before handling real candidate records.
- HTTPS termination and secret storage should be managed by the hosting platform.

## 13. Limitations

- Heuristic experience extraction recognizes patterns such as `<number> years`.
- Keyword scoring uses a fixed in-code skill list rather than dynamically parsed JD entities.
- Experience is normalized across the retrieved candidate set, not against a fixed requirement.
- The score is not a calibrated hiring model and should not replace recruiter judgment.
- No authentication, audit trail, candidate consent workflow, or database retention policy is implemented.
- Streamlit state is process-local and container restarts may remove uploaded files and output unless a persistent volume is configured.

## 14. Future Architecture Extensions

1. Introduce FastAPI or a separate backend service.
2. Add PostgreSQL for candidates, JDs, runs, audit events, and shortlist history.
3. Add object storage for resume documents.
4. Add queue-based asynchronous parsing and summarization.
5. Implement tenant-level authentication and role-based access control.
6. Add calibrated, explainable scoring and a configurable skill taxonomy.
7. Add structured telemetry, tracing, and model-call cost tracking.
