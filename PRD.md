# Product Requirements Document (PRD)

## 1. Product Overview

### 1.1 Product Name

Resume Screener and JD-Match Scoring Pipeline

### 1.2 Problem

Recruiters and hiring reviewers often need to process many resumes against a job description. Manual screening is repetitive, slow, and difficult to compare consistently.

### 1.3 Product Goal

Provide a simple tool that ingests PDF/DOCX resumes, compares them with a job description, ranks candidates by semantic and rule-based fit, explains the ranking, and exports a usable shortlist.

### 1.4 Intended Users

| Persona | Need |
|---|---|
| Recruiter | Quickly create an initial candidate shortlist |
| Hiring manager | Review the strongest candidates and score breakdown |
| Interviewer | Get a concise starting summary for discussion |
| Candidate screening project user | Demonstrate an end-to-end AI/ML application |

## 2. Success Metrics

| Metric | Target |
|---|---|
| Supported document upload | PDF and DOCX resumes accepted |
| Resume processing resilience | One parse failure does not stop the remaining batch |
| Shortlist export | CSV contains rank and score fields |
| Retrieval | Top-K is controllable and between 5 and 100 |
| Summary resilience | Offline fallback is available without OpenAI |
| Deployment | Docker image and Streamlit server expose port 8501 |

The product should be evaluated as a screening aid. It must not claim that a score proves candidate suitability or hiring fitness.

## 3. Product Scope

### 3.1 In Scope

- Paste or upload a `.txt` job description.
- Upload multiple PDF/DOCX resumes.
- Select a resume folder already available in the environment.
- Configure Top-K retrieval.
- Parse resume text.
- Extract years of experience.
- Detect basic education levels.
- Calculate fixed-skill keyword overlap.
- Generate semantic similarity using Sentence Transformers.
- Fall back to sklearn cosine similarity when FAISS is unavailable.
- Compute weighted final scores.
- Assign match tiers.
- Optionally generate AI summaries for the top-N candidates.
- Generate local fallback summaries.
- Show metrics and a score chart.
- Export the ranked shortlist to CSV.
- Optionally preview a LinkedIn profile from an OAuth token.

### 3.2 Out of Scope

- Applicant tracking system integration.
- Candidate authentication or public candidate portal.
- Multi-user accounts and role management.
- Persistent relational candidate and job databases.
- Resume rewriting or candidate communication.
- Automated hiring decisions or rejection automation.
- Advanced demographic or protected-attribute analysis.
- Calibrated machine-learning hiring decisions.
- Real-time ingestion from job boards.
- LinkedIn resume data used in ranking.

## 4. User Stories

### US-01: Provide a Job Description

As a recruiter, I can paste or upload a job description so it is available to the screening pipeline.

Acceptance criteria:

- Pasted text is trimmed.
- A `.txt` upload is read as UTF-8 text.
- An uploaded JD takes precedence over pasted text.
- A missing JD produces an error and prevents processing.

### US-02: Add Resumes

As a recruiter, I can upload PDF/DOCX resumes or select a folder so candidates can be screened.

Acceptance criteria:

- PDF and DOCX uploads are saved to `data/resumes`.
- Unsupported uploads are ignored.
- Folder discovery includes `.pdf` and `.docx` files only.
- A missing or empty resume set produces an error.

### US-03: Rank Candidates

As a recruiter, I can run the pipeline and receive a ranked Top-K shortlist.

Acceptance criteria:

- Semantic similarity is calculated against the JD.
- Keyword, experience, and education features contribute to the final score.
- The shortlist is sorted by descending final score.
- Each candidate receives a rank and match tier.

### US-04: Review Candidate Features

As a hiring manager, I can view a score breakdown and summary metrics.

Acceptance criteria:

- Resumes processed, strong-match count, average score, and top score are shown.
- A chart shows semantic, keyword, experience, and education dimensions.
- The ranked table includes rank, name, tier, final score, experience, and scores.

### US-05: Generate Candidate Summaries

As an interviewer, I can request summaries for the top-N ranked candidates.

Acceptance criteria:

- Summary generation is optional.
- The summary count is limited by the Top-N control.
- OpenAI summaries use clipped JD and resume text.
- Offline summary mode avoids OpenAI calls.
- API failure produces a clearly identifiable local fallback summary.

### US-06: Export Results

As a recruiter, I can download and retain the ranked shortlist.

Acceptance criteria:

- The latest shortlist is saved to `data/outputs/shortlist.csv`.
- The app provides a CSV download.
- CSV export excludes DataFrame index columns.

### US-07: Preview LinkedIn Profile

As a recruiter, I can preview basic metadata for an optional LinkedIn profile.

Acceptance criteria:

- The integration requires `LINKEDIN_ACCESS_TOKEN`.
- Missing configuration or API failure is reported.
- Profile preview does not affect candidate ranking.

## 5. Functional Requirements

| ID | Requirement |
|---|---|
| FR-01 | Accept JD text through a file uploader or text area |
| FR-02 | Accept multiple PDF/DOCX resume uploads |
| FR-03 | Discover supported resumes in a configured local folder |
| FR-04 | Extract text independently from PDF and DOCX documents |
| FR-05 | Continue processing if an individual resume cannot be parsed |
| FR-06 | Extract experience using recognized `<number> years` patterns |
| FR-07 | Assign education scores for doctorate, master, bachelor, diploma, and unknown levels |
| FR-08 | Calculate fixed-skill keyword overlap between JD and resume |
| FR-09 | Generate normalized semantic embeddings for JD and resumes |
| FR-10 | Retrieve up to Top-K candidates semantically |
| FR-11 | Use FAISS when available and cosine similarity otherwise |
| FR-12 | Apply 45/25/20/10 weights to semantic, keyword, experience, and education scores |
| FR-13 | Rank candidates descending and assign stable ranks |
| FR-14 | Assign Strong, Moderate, Weak, and Not Suitable tiers |
| FR-15 | Generate optional summaries for a bounded top-N set |
| FR-16 | Fall back locally if OpenAI is not configured or unavailable |
| FR-17 | Display metrics, chart, and ranked table |
| FR-18 | Save and download a CSV shortlist |
| FR-19 | Provide optional LinkedIn basic-profile preview |
| FR-20 | Load configuration from environment variables and `.env` |

## 6. Score Requirements

### 6.1 Composite Formula

`final_score = 100 * weighted sum of normalized semantic, keyword, experience, and education scores`

Weights:

- Semantic: 45%
- Keyword: 25%
- Experience: 20%
- Education: 10%

### 6.2 Tier Requirements

| Score | Tier |
|---:|---|
| 75–100 | Strong Match |
| 50–74.99 | Moderate Match |
| 25–49.99 | Weak Match |
| 0–24.99 | Not Suitable |

### 6.3 Scoring Constraints

- The result must remain from 0 to 100.
- Single-candidate normalization must not produce a zero/unstable result.
- Ranking must use descending final score.
- The experience score must be relative to the candidate set rather than a fixed industry requirement.
- Scoring must be presented as decision support and must allow recruiter review.

## 7. Non-Functional Requirements

| Category | Requirement |
|---|---|
| Usability | Streamlit controls and results must be usable on desktop and mobile layouts |
| Upload | Maximum Streamlit upload size is 200 MB |
| Privacy | API keys must be environment-based |
| Resilience | Batch processing must tolerate individual parse failures |
| Resilience | Screening must not require FAISS or OpenAI |
| Performance | Embedding model should load only once and be reused |
| Performance | LLM summaries should be limited to Top-N |
| Deployment | Container must serve the app on port 8501 |
| Security | Production credentials must not be stored in source control |
| Auditability | Exported CSV must retain score dimensions and tier |

## 8. Operational Requirements

- Local setup uses `pip install -r requirements.txt`.
- The app runs with `streamlit run app.py`.
- Docker is the supported production packaging mechanism.
- Environment secrets are configured in the platform, not source code.
- Azure deployments may use GitHub Actions and Azure Container Registry.
- Deployment storage must be persistent if uploaded resumes and output must survive restarts.

## 9. Risks

| Risk | Impact | Mitigation |
|---|---|---|
| PDF text extraction quality is low | Incorrect features and semantic matching | Capture parse failures and allow recruiter review of raw text |
| Heuristic experience parsing is incomplete | Inaccurate experience score | Improve parser with range/year-duration and date logic |
| Fixed skill list misses JD skills | Keyword score understates fit | Add a configurable skill taxonomy |
| Relative experience normalization biases scoring | Candidates appear better or worse depending on batch | Add a role-specific required-experience baseline |
| Bias or invalid hiring use | Harmful candidate decisions | Label as decision support and require human review |
| OpenAI quota or outage | Missing summaries | Deterministic offline fallback |
| LinkedIn API restrictions | Preview unavailable | Keep it optional and show a clear warning |
| Container filesystem loss | Uploaded resumes or CSV disappear | Configure persistent storage or object storage |

## 10. Acceptance Scenarios

### Scenario A: Successful Screening

Given a valid JD and at least one supported resume:

1. The app creates candidate features.
2. The app retrieves Top-K candidates.
3. The app assigns weighted scores and tiers.
4. The app shows metrics and a score chart.
5. The app saves and enables download of `shortlist.csv`.

### Scenario B: OpenAI Unavailable

Given summary generation is enabled and OpenAI is unavailable:

1. The app detects the error.
2. The app generates fallback summaries.
3. The app warns the recruiter that fallback summaries were used.
4. Candidate ranking remains available.

### Scenario C: Parse Failure

Given a corrupt PDF or unsupported embedded content:

1. The app records `[PARSE_ERROR]`.
2. The remaining candidates continue processing.
3. The candidate can appear with fallback feature values.

### Scenario D: No Resumes

Given no PDF/DOCX candidates in the selected folder:

1. The app shows a clear error.
2. The pipeline does not attempt embeddings or scoring.

## 11. Release Requirements

- README setup instructions are accurate.
- Required dependencies are in `requirements.txt`.
- Docker build succeeds.
- Streamlit starts on the configured port.
- JD and resume test inputs complete the pipeline.
- CSV export is readable.
- Secrets are not committed.
- Known AI and screening limitations are disclosed in UI or documentation.
