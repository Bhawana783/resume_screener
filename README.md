# Resume Screener and JD-Match Scoring Pipeline

End-to-end candidate screening workflow that ingests resumes, parses PDF and DOCX files, computes semantic plus rule-based matching scores against a job description, and outputs a ranked shortlist with optional LLM summaries.

## System Architecture

1. Ingestion (`src/ingest.py`)
2. Parsing (`src/parser.py`)
3. Feature Processing (`src/processor.py`)
4. Embedding and Semantic Retrieval (`src/embedder.py`, `src/rag_engine.py`)
5. Composite Scoring (`src/scorer.py`)
6. LLM Candidate Summaries (`src/llm_summary.py`)
7. Responsive Dashboard (`app.py`)

## Project Structure

```text
resume_screener/
├── data/
│   ├── resumes/
│   ├── job_descriptions/
│   └── outputs/
├── src/
│   ├── __init__.py
│   ├── ingest.py
│   ├── parser.py
│   ├── processor.py
│   ├── embedder.py
│   ├── rag_engine.py
│   ├── scorer.py
│   ├── llm_summary.py
│   └── utils.py
├── app.py
├── requirements.txt
└── .env.example
```

## Setup

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Set environment variables in `.env`:

- `OPENAI_API_KEY` for LLM summaries.
- `OPENAI_MODEL` optional model override.
- `LINKEDIN_ACCESS_TOKEN` optional LinkedIn API token.

## Run

```bash
streamlit run app.py
```

## Usage Flow

1. Upload or paste a job description.
2. Upload resume files (`.pdf`, `.docx`) or point to a local resume folder.
3. Set Top-K retrieval count.
4. Optional: enable LLM summaries for the top N candidates.
5. Run pipeline and export ranked shortlist CSV.

## Scoring Formula

Final score uses weighted normalized factors:

- Semantic similarity: 0.45
- Keyword overlap: 0.25
- Experience score: 0.20
- Education score: 0.10

For a candidate feature vector $x=[s,k,e,d]$ and weights $w=[0.45,0.25,0.20,0.10]$:

$$
	ext{final\_score}=100\times(\text{normalize}(x)\cdot w)
$$

## Real-World Readiness Notes

- Handles parse failures without crashing the full batch.
- Uses FAISS when available and falls back to cosine similarity search when FAISS is unavailable.
- Stores generated shortlist in `data/outputs/shortlist.csv`.
- LLM summary generation is intentionally top-N bounded to control cost and latency.
- LinkedIn endpoint support depends on token scope and partner permissions.

## 4-Week Delivery Mapping

- Week 1: Ingestion and parser completed.
- Week 2: Embedding plus retrieval completed.
- Week 3: Composite scoring plus LLM summaries completed.
- Week 4: Responsive Streamlit dashboard and CSV export completed.
