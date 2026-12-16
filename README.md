# Resume Screener and JD-Match Scoring Pipeline

## Overview

The Resume Screener is an end-to-end application that compares candidate resumes with a job description and produces a ranked shortlist. It combines semantic similarity with rule-based experience, education, and keyword signals.

The system supports PDF and DOCX resumes and accepts a job description through pasted text or a plain text file. Recruiters can configure the number of candidates to retrieve, optionally generate AI summaries, and export the final ranking as a CSV file.

## Problem It Solves

Manual resume screening is repetitive and difficult to perform consistently across a large candidate pool. Recruiters must repeatedly review skills, experience, education, and project alignment for every application.

This project creates a structured and repeatable screening workflow that converts resumes and job descriptions into comparable signals, ranks candidates, and provides a concise shortlist for human review. It is intended to support recruiter decisions and does not replace human judgment or automate hiring decisions.

## How It Works

The application uses a seven-stage pipeline:

1. **Provide the job description**

   The recruiter pastes a job description or uploads a text file.

2. **Add candidate resumes**

   PDF and DOCX resumes are uploaded or loaded from a configured local folder.

3. **Extract resume content**

   The parser reads text from supported PDF and DOCX documents. Parsing failures are handled individually so that one invalid resume does not stop the complete batch.

4. **Build candidate features**

   The processor identifies years of experience, education level, and matches between the job description and a fixed set of relevant skills. It also retains the resume text for semantic analysis.

5. **Measure semantic similarity**

   Resume and job-description text are converted into embeddings using the all-MiniLM-L6-v2 sentence-transformer model. FAISS performs semantic retrieval when it is available, and the system automatically falls back to cosine similarity if FAISS is unavailable.

6. **Calculate the final ranking**

   The system combines four weighted factors:

   - Semantic similarity: 45 percent
   - JD keyword overlap: 25 percent
   - Experience: 20 percent
   - Education: 10 percent

   The final scores are normalized to a range from 0 to 100. Candidates are sorted from highest to lowest score and assigned a Strong, Moderate, Weak, or Not Suitable match tier.

7. **Generate summaries and export results**

   The top-N candidates can receive concise AI-generated summaries. If OpenAI is unavailable or offline summary mode is selected, the application creates a deterministic local fallback summary. The final results are displayed in the Streamlit interface and saved as a CSV shortlist.

## Application Flow

The recruiter starts the application, enters or uploads a job description, adds resumes, selects the retrieval and summary settings, and runs the pipeline. The dashboard then shows:

- The number of resumes processed
- Strong-match count
- Average and highest candidate scores
- A score-breakdown chart
- A ranked candidate table
- An option to download the shortlist

The application also saves the latest result in the data outputs folder.

## System Components

- **Ingestion:** Finds uploaded and local PDF/DOCX resumes and supports an optional LinkedIn profile preview.
- **Parsing:** Extracts text from PDF and DOCX files.
- **Feature processing:** Calculates experience, education, and keyword features.
- **Embedding:** Converts resume and job-description text into semantic vectors.
- **Retrieval:** Selects the most relevant candidates using FAISS or cosine similarity.
- **Scoring:** Applies the weighted scoring model and match-tier thresholds.
- **Summarization:** Generates top-N OpenAI summaries or local fallback summaries.
- **Dashboard:** Provides the Streamlit controls, metrics, chart, ranked table, and CSV download.

## Key Features

- PDF and DOCX resume support
- Pasted or uploaded job descriptions
- Semantic and rule-based candidate scoring
- Configurable Top-K retrieval
- Ranked candidate shortlists
- Optional LLM summaries
- Offline summary fallback
- CSV export
- Docker deployment support
- Azure App Service deployment support

## Configuration

The application reads configuration from environment variables and an optional local environment file.

- `OPENAI_API_KEY` enables LLM summaries.
- `OPENAI_MODEL` optionally overrides the default OpenAI model.
- `LINKEDIN_ACCESS_TOKEN` enables the optional LinkedIn profile preview.

API keys should be stored in environment variables or the hosting platform's secret manager, not committed to the repository.

## Local Setup

1. Open a terminal in the `resume_screener` project directory.
2. Create a Python virtual environment with `python -m venv .venv`.
3. Activate the environment on Windows with `.venv\Scripts\Activate.ps1`.
4. Install the dependencies with `pip install -r requirements.txt`.
5. Create a local environment file from `.env.example` by running `copy .env.example .env`.
6. Optionally add `OPENAI_API_KEY` and `LINKEDIN_ACCESS_TOKEN` to `.env`. OpenAI and LinkedIn are not required to run the screening pipeline; offline summaries can be used instead.
7. Start the application with `streamlit run app.py`.
8. Open the local URL shown in the terminal. Use the sidebar to provide a job description, add resumes, configure Top-K retrieval, and run the pipeline.

## Deployment

The project includes Docker support and is configured to serve the Streamlit application on port 8501. It can be deployed to Render, Azure App Service, Fly.io, a cloud virtual machine, or a similar container hosting platform.

The repository also includes GitHub Actions workflows for Docker build validation and Azure Web App deployment. Production deployments should use platform-managed secrets and persistent storage if uploaded resumes and generated shortlists must survive container restarts.

## Responsible Use

The Resume Screener is a decision-support tool. Scores and summaries are based on extracted text and heuristic features and should not be used as the sole basis for hiring or rejection decisions. Recruiters should review candidate evidence, understand model limitations, and apply fair and consistent human review.
