# Low-Level Design (LLD)

## 1. Module Structure

```text
app.py
src/
  ingest.py
  parser.py
  processor.py
  embedder.py
  rag_engine.py
  scorer.py
  llm_summary.py
  utils.py
```

## 2. Configuration and Constants

Defined in `src/utils.py`:

| Name | Default | Purpose |
|---|---:|---|
| `DATA_DIR` | `data` | Root for local application data |
| `RESUME_DIR` | `data/resumes` | Resume upload and discovery directory |
| `JD_DIR` | `data/job_descriptions` | Reserved JD storage directory |
| `OUTPUT_DIR` | `data/outputs` | Ranked CSV output directory |
| `DEFAULT_TOP_K` | `20` | Default semantic retrieval count |
| `DEFAULT_SUMMARY_TOP_N` | `10` | Default number of summaries |

Environment variables:

| Variable | Required | Behavior |
|---|---|---|
| `OPENAI_API_KEY` | No | Enables OpenAI summaries |
| `OPENAI_MODEL` | No | Overrides the default `gpt-4o-mini` model |
| `LINKEDIN_ACCESS_TOKEN` | No | Enables LinkedIn preview lookup |

## 3. `app.py`

### 3.1 Responsibilities

- Configures the Streamlit page.
- Injects application CSS.
- Builds sidebar controls.
- Loads JD text from an upload or text area.
- Saves uploaded resumes.
- Executes the pipeline.
- Displays metrics, chart, ranked table, and CSV download.

### 3.2 Key Functions

| Function | Input | Output | Behavior |
|---|---|---|---|
| `_inject_styles()` | None | None | Inserts CSS into the Streamlit page |
| `_save_uploaded_resumes(uploaded_files)` | Streamlit uploads | Saved file count | Saves PDF/DOCX uploads to `RESUME_DIR` |
| `_load_jd_text(uploaded_jd_file, jd_text_input)` | Uploaded `.txt` or text | JD text | Prefers uploaded JD; otherwise trims pasted text |
| `_render_metrics(top_df, resume_count)` | Ranked DataFrame, count | None | Renders four metric cards |
| `_render_top_table(top_df)` | Ranked DataFrame | None | Renders selected display columns |
| `main()` | None | None | Runs the complete UI and pipeline |

### 3.3 UI State

```text
job_description <- uploaded text file or textarea
resume_folder <- string path
uploaded_resumes <- one or more Streamlit file uploads
top_k <- integer, range 5-100
generate_ai_summaries <- boolean
force_offline_summaries <- boolean
top_n_summaries <- integer, range 1-30
linkedin_url <- optional string
```

### 3.4 Pipeline Error Handling

- Missing JD: Streamlit error and return.
- Missing resumes: Streamlit error and return.
- Empty candidate DataFrame: Streamlit error and return.
- Individual parsing failures are retained as candidate records.
- LinkedIn failures produce a warning.
- OpenAI failures are reported and represented through fallback summaries.

## 4. `src/ingest.py`

### 4.1 Constants

`SUPPORTED_RESUME_TYPES = {".pdf", ".docx"}`

### 4.2 `load_resumes_from_folder(folder)`

Algorithm:

1. Return an empty list if the folder does not exist.
2. Sort directory entries by filename.
3. Include regular files whose suffix is `.pdf` or `.docx`.
4. Return:

```python
{
    "file_path": str(file_path),
    "name": file_path.stem,
    "source": "upload",
}
```

### 4.3 `fetch_linkedin_profile(profile_url)`

1. Return `ValueError` if no bearer token is configured.
2. Request LinkedIn `/v2/me`.
3. Set the authorization header to `Bearer <token>`.
4. Request fields `id,firstName,lastName,headline,summary`.
5. Parse localized English values.
6. Return name, headline, summary, source, raw response, and profile URL.
7. Propagate HTTP or network errors to the caller.

## 5. `src/parser.py`

### 5.1 PDF Extraction

`extract_text_from_pdf(path)`:

1. Open the file with PyMuPDF.
2. Extract text from every page.
3. Join page text with newline characters.
4. Always close the document.

### 5.2 DOCX Extraction

`extract_text_from_docx(path)` calls `docx2txt.process(path)`.

### 5.3 Dispatch

`extract_text(path)` chooses `.pdf` or `.docx` by lowercase suffix. Unsupported extensions raise `ValueError`.

## 6. `src/processor.py`

### 6.1 Skill Keyword List

The fixed list includes Python, SQL, machine learning, deep learning, TensorFlow, PyTorch, NLP, pandas, NumPy, Docker, AWS, API, LLM, LangChain, scikit-learn, Java, React, and FastAPI.

### 6.2 `parse_years_experience(text)`

- Converts text to lowercase.
- Uses regex `(\d+)\+?\s*years?`.
- Converts matches to integers.
- Returns the maximum match.
- Returns `0.0` when no match exists.

### 6.3 `extract_education_score(text)`

| Detected term | Score |
|---|---:|
| PhD or doctorate | 1.0 |
| Master, MSc, or MBA | 0.8 |
| Bachelor, B.Tech, or B.E. | 0.6 |
| Diploma | 0.4 |
| No recognized level | 0.2 |

### 6.4 `keyword_match_score(resume_text, jd_text)`

1. Select configured skill keywords present in the JD.
2. Return `0.0` if no configured keyword appears.
3. Create a binary hit vector for the resume.
4. Return the mean of the hit vector.

### 6.5 `build_dataframe(resume_files, jd_text)`

For each resume:

1. Call `extract_text`.
2. Catch exceptions and store `[PARSE_ERROR] <error>`.
3. Add name, source, raw text, experience years, education score, and keyword score.

After all records:

1. Return an empty DataFrame with a known column contract if no rows exist.
2. Determine the maximum experience in the set.
3. Define `experience_score = years_experience / max(maximum_experience, 1)`.

This makes experience a relative, per-run score.

## 7. `src/embedder.py`

### 7.1 Model

- Model: `all-MiniLM-L6-v2`
- Cache: module-level `_model`
- Library: `sentence-transformers`

`get_model()` returns the cached model or loads it lazily. It raises `ModuleNotFoundError` if the library is unavailable.

### 7.2 `embed_texts(texts)`

1. Encode the complete text list to NumPy.
2. Convert embeddings to `float32`.
3. Divide each row by its L2 norm.
4. Substitute `1.0` for a zero norm before division.

### 7.3 FAISS Index

`build_faiss_index(embeddings)` creates `faiss.IndexFlatIP(dim)` and adds the normalized embeddings. It returns `None` when FAISS is unavailable.

The index uses inner product, which is cosine similarity because embeddings are normalized.

## 8. `src/rag_engine.py`

### 8.1 `_safe_k(total_items, k)`

Returns `max(1, min(total_items, k))`.

### 8.2 `retrieve_top_k(df, jd_text, k)`

1. Return a copy if the DataFrame is empty.
2. Read `raw_text` for each resume.
3. Create `resume_texts + [jd_text]`.
4. Embed every text.
5. Split the result into resume embeddings and JD embedding.
6. Cap K to the resume count.
7. If FAISS is available:
   - Search the index with the JD embedding.
   - Select matching DataFrame rows by returned indices.
   - Clip returned scores to `[0, 1]`.
8. Otherwise:
   - Calculate sklearn cosine similarity.
   - Sort descending.
   - Select Top-K.
   - Clip scores to `[0, 1]`.
9. Reset the result index.

## 9. `src/scorer.py`

### 9.1 Weight Map

```python
WEIGHTS = {
    "semantic_score": 0.45,
    "keyword_score": 0.25,
    "experience_score": 0.20,
    "education_score": 0.10,
}
```

### 9.2 `_normalize_columns(df, score_cols)`

- Fill missing values with zero.
- Use `MinMaxScaler`.
- For a single candidate, return an array of ones.
- Otherwise fit and transform all rows.

### 9.3 `compute_final_scores(df)`

1. Reject missing score columns.
2. Normalize the four score columns.
3. Multiply the normalized row vector by weights.
4. Multiply by 100 and round to two decimals.
5. Rank with descending score and first-occurrence tie breaking.
6. Sort descending and reset index.

### 9.4 `add_tier_labels(df)`

| Threshold | Tier |
|---|---|
| >= 75 | Strong Match |
| >= 50 | Moderate Match |
| >= 25 | Weak Match |
| < 25 | Not Suitable |

## 10. `src/llm_summary.py`

### 10.1 OpenAI Client

`_build_client()` reads `OPENAI_API_KEY` and raises `ValueError` if absent.

### 10.2 LLM Request

- Model: `OPENAI_MODEL` or `gpt-4o-mini`
- Temperature: `0.3`
- Maximum response: `220` tokens
- Resume text limit: 2,500 characters
- JD text limit: 1,500 characters
- Expected format: three sentences covering qualifications, gaps, and recommendation.

### 10.3 `batch_summarise(df, jd_text, top_n, use_llm)`

Iterates over `df.head(top_n)`:

- Offline mode: always call `_fallback_summary`.
- Online mode: call `generate_summary`.
- Catch every exception and replace the result with `_fallback_summary`.

No API call is made for candidates after the Top-N boundary.

### 10.4 `count_fallback_summaries(df)`

Counts summaries whose text starts with `Fallback summary:`.

### 10.5 Offline Fallback

The fallback uses:

- Candidate name
- Extracted years
- Keyword alignment percentage
- Semantic percentage
- Final score
- Recommendation: Strong, Moderate, Weak, or Pass

It always produces one three-sentence summary.

## 11. `src/utils.py`

| Function | Behavior |
|---|---|
| `ensure_directories()` | Creates all three configured directories |
| `get_env(name, default)` | Reads an environment variable or returns the default |
| `safe_clip_text(text, limit)` | Trims at a word boundary and appends ` ...` |

`load_dotenv()` is called on module import, supporting `.env` local configuration.

## 12. Persistent Output Contract

`data/outputs/shortlist.csv` contains the ranked DataFrame, including raw text and summary fields.

The CSV is written with `index=False`. Uploaded resume files are written without renaming collisions: an upload whose filename already exists replaces the existing file in `data/resumes`.

## 13. Docker and Runtime

The Docker image:

- Uses `python:3.11-slim`.
- Installs build tools and Git.
- Installs `requirements.txt`.
- Copies all repository files.
- Exposes port 8501.
- Runs Streamlit headlessly.

The Procfile starts Streamlit using a platform-provided `$PORT`.

## 14. Test and Validation Plan

Recommended focused tests:

| Area | Test |
|---|---|
| PDF parsing | Known PDF returns non-empty text |
| DOCX parsing | Known DOCX returns non-empty text |
| Unsupported file | Raises `ValueError` |
| Experience regex | Handles `5 years`, `7+ years`, and no match |
| Education | Correctly scores PhD, master, bachelor, diploma, and unknown |
| Keyword score | Returns expected binary mean for JD and resume text |
| Experience normalization | Uses sample maximum and handles a single candidate |
| Semantic fallback | Produces top-K rows when FAISS is unavailable |
| Scoring | Applies weights and produces a 0–100 final score |
| Ranking | Sorts descending and assigns stable first-match ranks |
| Tiers | Boundary tests at 75, 50, 25 |
| Summaries | Offline and API-failure paths return fallback text |
| App flow | Missing JD, missing resume, and successful CSV export |

## 15. Known Implementation Caveats

- Parse exceptions are represented as text rather than structured parse status.
- The in-code keyword list is not configurable through the UI.
- No retry or backoff is implemented for OpenAI or LinkedIn calls.
- File names are used as candidate names.
- The LinkedIn profile preview is not merged into candidate features.
- No database, migration, API schema, or authentication layer exists.
- Generated output and uploaded resumes require persistent storage for container deployments.
