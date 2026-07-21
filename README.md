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

## Run Locally

```bash
streamlit run app.py
```

Open the URL shown by Streamlit in your browser, then upload a job description and resumes from the sidebar.

## Production Deployment

The most professional deployment path for this project is Docker-based hosting on a platform such as Render, Azure App Service, Fly.io, or a cloud VM. This keeps the Streamlit app and Python dependencies consistent between development and production.

### Docker Build

```bash
docker build -t resume-screener .
docker run --rm -p 8501:8501 --env-file .env resume-screener
```

The container exposes port `8501`, which is the default Streamlit port.

### Recommended Hosting Flow

1. Create a GitHub repository for the project.
2. Add secrets in the hosting platform, not in source control.
3. Deploy from the repository using the Dockerfile in this project.
4. Set the start command to `streamlit run app.py --server.address=0.0.0.0 --server.port=8501` if the platform asks for one.
5. Confirm the app loads, then test resume upload, JD entry, and shortlist export.

### Best Platforms For A Resume

1. Render: simple Docker deploy, good for showing practical cloud deployment skills.
2. Azure App Service: best if you want to highlight enterprise/cloud familiarity.
3. Fly.io or a cloud VM: good for showing infrastructure ownership and Docker skills.
4. Streamlit Community Cloud: fastest demo option, but less professional than Docker-backed hosting.

### What To Mention On Your Resume

- Deployed a Streamlit-based resume screening application with Docker.
- Managed secure configuration through environment variables for API keys.
- Built a fallback path for offline summaries and FAISS-free similarity search.
- Exported ranked candidate shortlists to CSV for recruiter workflows.

## Azure App Service (recommended)

This project includes a Dockerfile and is ready to deploy to Azure App Service (Web App for Containers). Below are CLI steps to create resources, push a container to Azure Container Registry (ACR), and configure the Web App. You can also use the included GitHub Actions workflow to build + deploy automatically.

Replace the placeholder names (resource group, registry name, webapp name) with your own.

1) Login and create resource group

```bash
az login
az group create --name myResourceGroup --location eastus
```

2) Create an Azure Container Registry (ACR)

```bash
az acr create --resource-group myResourceGroup --name MyUniqueAcrName --sku Standard --admin-enabled true
```

3) Build and push the Docker image to ACR (server-side build)

```bash
az acr build --registry MyUniqueAcrName --image resume-screener:latest .
```

4) Create an App Service plan and a Web App for Containers

```bash
az appservice plan create --name myPlan --resource-group myResourceGroup --is-linux --sku B1
az webapp create --resource-group myResourceGroup --plan myPlan --name my-webapp-name --deployment-container-image-name MyUniqueAcrName.azurecr.io/resume-screener:latest
```

5) Configure container registry credentials (if not using managed identity)

```bash
acr_username=$(az acr credential show -n MyUniqueAcrName --query "username" -o tsv)
acr_password=$(az acr credential show -n MyUniqueAcrName --query "passwords[0].value" -o tsv)

az webapp config container set --name my-webapp-name --resource-group myResourceGroup \
	--docker-custom-image-name MyUniqueAcrName.azurecr.io/resume-screener:latest \
	--docker-registry-server-url https://MyUniqueAcrName.azurecr.io \
	--docker-registry-server-user "$acr_username" \
	--docker-registry-server-password "$acr_password"
```

6) Set runtime environment variables (secrets) in App Settings

```bash
az webapp config appsettings set --resource-group myResourceGroup --name my-webapp-name --settings \
	OPENAI_API_KEY="<your_openai_key>" \
	OPENAI_MODEL="gpt-4o-mini" \
	LINKEDIN_ACCESS_TOKEN=""
```

7) View logs and tail them while debugging

```bash
az webapp log config --name my-webapp-name --resource-group myResourceGroup --docker-container-logging filesystem
az webapp log tail --name my-webapp-name --resource-group myResourceGroup
```

GitHub Actions automation (recommended)

1. Create a service principal and store the JSON in the repository secret `AZURE_CREDENTIALS`:

```bash
az ad sp create-for-rbac --name "github-actions-acr" --role contributor --scopes /subscriptions/<SUBSCRIPTION_ID>/resourceGroups/myResourceGroup --sdk-auth
# Copy the output JSON into GitHub secret AZURE_CREDENTIALS
```

2. Create two additional repository secrets: `ACR_NAME` (e.g. MyUniqueAcrName) and `WEBAPP_NAME` (e.g. my-webapp-name).

3. Add the provided GitHub Actions workflow `.github/workflows/azure-deploy.yml` to your repo (created below). On push to `main` it will build the image into ACR and deploy the latest image to your Web App.

Security notes

- Never store credentials in the repository; use GitHub Secrets or Azure Key Vault.
- Use managed identities where possible for production deployments.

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
