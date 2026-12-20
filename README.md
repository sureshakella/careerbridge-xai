# CareerBridge XAI

**Explainable, offline-first job recommendation and career-intelligence platform: match resumes to roles using hybrid retrieval, with transparent scores, skill-graph pivots, and counterfactual fairness audits.**

![Status](https://img.shields.io/badge/status-feature--frozen%20prototype-blue) ![Python](https://img.shields.io/badge/python-3.12-3776AB) ![FastAPI](https://img.shields.io/badge/backend-FastAPI-009688) ![React](https://img.shields.io/badge/frontend-React%20%2B%20Vite-61DAFB)

CareerBridge XAI matches candidate resumes and skill profiles against a local job corpus. It combines dense semantic embeddings with lexical BM25 retrieval via Reciprocal Rank Fusion (RRF), explains every match with skill-coverage breakdowns, recommends adjacent and pivot skills using a NetworkX co-occurrence graph, audits demographic invariance, and governs an evolving skill taxonomy with human-in-the-loop approval.

Built as an M.Tech AI/ML capstone project and implemented as a working end-to-end prototype.

---

## Table of Contents

* [Why this project](#why-this-project)
* [How it works](#how-it-works)
* [Key features](#key-features)
* [Retrieval pipeline](#retrieval-pipeline)
* [Explainability and fairness](#explainability-and-fairness)
* [Security and persistence](#security-and-persistence)
* [Application Screenshots](#application-screenshots)
* [Tech stack](#tech-stack)
* [Storage](#storage)
* [Local setup](#local-setup)
* [API overview](#api-overview)
* [Prototype validation](#prototype-validation)
* [Limitations](#limitations)
* [Roadmap](#roadmap)
* [Disclaimer](#disclaimer)
* [Repository note](#repository-note)

---

## Why this project

Traditional job boards rely on opaque keyword filters or black-box ranking models. Candidates rarely understand *why* a role appeared, *which* skills are missing, or *what* to learn next to pivot into a target role. Meanwhile, evaluators and HR teams lack lightweight tools to verify whether demographic tokens (names, gender, pronouns) shift rankings, and static skill lists quickly go stale as new frameworks emerge.

CareerBridge XAI brings transparent hybrid retrieval, skill-graph navigation, counterfactual fairness auditing, and controlled taxonomy governance together in a single offline-first application.

## How it works

```mermaid
flowchart LR
    subgraph A["1. Resume & Profile"]
        P["PDF Resume / Skills"] --> EX["Skill extraction (skills_vocab)"] --> ST["Auto-match & profile save"]
    end

    subgraph B["2. Hybrid retrieval & Graph"]
        J[("SQLite job corpus")] --> D["Dense (FAISS / MiniLM)"]
        J --> B2["Lexical (BM25)"]
        D --> RRF["Reciprocal Rank Fusion"]
        B2 --> RRF
        J --> G["SkillGraph (NetworkX)"]
    end

    subgraph C["3. Explain, Pivot & Audit"]
        RRF --> OUT["Ranked jobs + matched/missing skills"]
        G --> PIV["Adjacent & pivot skills"]
        RRF --> FA["Counterfactual fairness audit"]
        OUT --> RAG["Local RAG Assistant"]
    end

    ST --> D
    ST --> B2
    ST --> G
```

1. **Ingest** a candidate PDF resume (or enter skills manually) and extract verified skills against the dynamic `skills_vocab` table.
2. **Retrieve** top-k jobs using parallel dense semantic search (FAISS) and lexical search (BM25).
3. **Fuse** both rankings with Reciprocal Rank Fusion (RRF) and compute skill-coverage and matched/missing skill chips.
4. **Navigate** career transitions using a NetworkX skill co-occurrence graph for cold-start adjacency and pivot bridges.
5. **Audit** ranking stability via counterfactual demographic perturbations and optional Blind PII Redaction.
6. **Govern** newly discovered technical terms via an admin-moderated `pending` queue before they enter the live vocabulary.

## Key features

### Hybrid matching and XAI output

* Parallel semantic (`all-MiniLM-L6-v2` + FAISS) and keyword (BM25) retrieval merged with RRF.
* Every job card surfaces `RRF`, `Dense`, `BM25`, and `Coverage %` scores alongside matched (`✓`) and missing (`+`) skill chips, salary, experience, and direct **Apply Now** links.
* Uploading a PDF resume extracts skills, displays detected pills in the top bar, switches to **Hybrid Matcher**, and triggers job matching automatically—users can still edit the skills and re-run matching anytime.

### Skill graph, RAG assistant, and dynamic taxonomy

* **NetworkX Skill Graph:** Infers adjacent skills for cold-start discovery and ranks missing bridge skills for a target role.
* **Local RAG Assistant:** Answers interview-prep and skill-gap questions grounded in retrieved top-k jobs and graph adjacency (supports local Ollama with offline fallback).
* **Dynamic `skills_vocab`:** Stores technical terms in SQLite with three states (`approved`, `pending`, `ignored`). Unknown terms from resumes and new job postings are logged to `pending` until an admin approves or ignores them.

### Fairness Lab and Benchmarks (Evaluator View)

* Zero-login **Evaluator View** toggle keeps the default Candidate interface uncluttered while giving reviewers one-click access to:
  * **Fairness Lab:** Tests counterfactual invariance (e.g., *Rahul Sharma / Male* vs. *Priya Nair / Female*) with optional Blind PII Redaction, reporting **Jaccard Overlap**, **Max Rank Delta**, and **Mean Score Delta**.
  * **Benchmarks:** Visualizes `Recall@10`, `nDCG@5`, and `MRR` from `docs/benchmarks.json`.

### Interfaces

|Role|Can do|
|-|-|
|**Candidate (`user` / guest)**|Upload PDF resume for instant auto-matching, edit skills and re-match, view Skill Graph & Pivot recommendations, query the RAG Assistant, save skills & manage persisted PDF resume (when signed in)|
|**Evaluator (UI toggle)**|Inspect read-only Fairness Lab audits and retrieval benchmark charts without requiring a separate login|
|**Admin (`admin`)**|Add, edit, delete, and filter jobs in the catalog; rebuild the FAISS index and reload ML state; review and **Approve / Ignore** pending skills in `skills_vocab`|

## Retrieval pipeline

Job descriptions and resumes rarely share identical phrasing, yet exact framework names still matter. The pipeline combines both signals:

1. **Query:** Extracted skills or user-edited keywords form the retrieval query.
2. **Semantic search:** The query is embedded with `all-MiniLM-L6-v2` and matched against the FAISS job index.
3. **Keyword search:** BM25 scores job postings on exact lexical term relevance.
4. **Hybrid ranking:** Both ranked lists are merged using Reciprocal Rank Fusion (RRF).
5. **Skill explanation:** Each result is annotated with matched skills, missing skills, and skill-coverage percentage against `skills_vocab`.
6. **Downstream grounding:** Top-k results feed both the **RAG Assistant** and **Fairness Lab** audits.

## Explainability and fairness

* **Transparent scoring:** Every recommendation exposes component scores (`Dense`, `BM25`, `RRF`, `Coverage %`) and exact skill diffs rather than a single opaque score.
* **Counterfactual invariance auditing:** Compares original and demographically perturbed resumes under identical technical skills.
* **Blind PII redaction:** Optional preprocessing strips names, gender markers, and pronouns before ranking so evaluators can verify score/rank drift drops to zero.
* **Controlled vocabulary:** Three-state (`approved` / `pending` / `ignored`) governance prevents noisy tokens from leaking into explanations and skill-gap advice.

## Security and persistence

* **Authentication & RBAC:** Direct `bcrypt` password hashing and HS256 JWT tokens via FastAPI dependencies (`get_current_user`, `require_admin`).
* **Parameterised SQL:** All SQLite queries in `jobs_repo.py`, `users_repo.py`, and `skills_repo.py` are strictly parameterized.
* **Atomic per-user resume storage:** Signed-in users store one active PDF at `data/resumes/{user_id}.pdf`. Uploading a new file overwrites the old one cleanly, with protected **Download** and **Delete** endpoints.
* **Hot-reloadable ML state:** Admins can rebuild `models/jobs.faiss` and reload `HybridRanker` and `SkillGraph` in-process without restarting the server.

## Application Screenshots

*(Add screenshots to `docs/images/` once captured from the frozen build.)*

### 1. On Launch View

![Skill Graph and Pivot](docs/images/onload.png)

### 2. Hybrid Matcher & Resume Auto-Match

![Hybrid Matcher](docs/images/hybrid-matcher.png)
![Resume Auto-Match](docs/images/resume-upload.png)

### 3. Skill Graph & Career Pivot

![Skill Graph and Pivot](docs/images/skill-graph-pivot.png)

### 4. RAG Assistant

![RAG Assistant](docs/images/rag-assistant.png)

### 5. Login

![Login](docs/images/login.png)

### 6. Evaluator View — Fairness Lab

![Fairness Lab](docs/images/fairness-lab.png)

### 7. Evaluator View — Retrieval Benchmarks

![Benchmarks](docs/images/benchmarks.png)

### 8. Admin Panel & Pending Skills Queue

![Admin Panel](docs/images/admin-panel.png)

## Tech stack

|Component|Technology|
|-|-|
|Language|Python 3.12|
|Backend API|FastAPI, served with Uvicorn|
|Frontend|React, Vite, Tailwind CSS, Recharts, Lucide Icons|
|Database|SQLite (`data/careerbridge.db`)|
|Auth & Security|`bcrypt`, HS256 JWT (`PyJWT` / `python-jose`)|
|PDF Parsing|`pypdf`|
|Embeddings|`sentence-transformers/all-MiniLM-L6-v2`|
|Vector index|FAISS (`models/jobs.faiss`)|
|Keyword retrieval|BM25|
|Rank fusion|Reciprocal Rank Fusion (RRF)|
|Skill graph|NetworkX|
|Local RAG|Ollama (optional) with offline deterministic fallback|

## Storage

|Store|Holds|
|-|-|
|**SQLite (`data/careerbridge.db`)**|`jobs` catalog, `users` accounts (including `saved_skills` & resume metadata), and `skills_vocab` taxonomy|
|**FAISS (`models/jobs.faiss` + `job_ids.npy`)**|Dense vector index of job postings aligned by job ID|
|**Local filesystem (`data/resumes/`)**|One active PDF resume per authenticated user (`{user_id}.pdf`)|
|**Static evaluation file (`docs/benchmarks.json`)**|Offline `Recall@10`, `nDCG@5`, and `MRR` benchmark metrics|

## Local setup

### Prerequisites

* **Python 3.12** (recommended via `uv`)
* **Node.js 18+** and `npm`
* **Optional:** Ollama running locally for LLM-backed RAG responses (falls back to deterministic offline answers if unavailable)

### 1. Clone and set up backend

```bash
git clone <your-repo-url>
cd careerbridge-xai

uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -r backend/requirements.txt
```

### 2. Build the FAISS index

Generate `models/jobs.faiss` and `models/job_ids.npy` from `data/careerbridge.db` (if not already present):

```bash
python -m backend.scripts.build_index
```

### 3. Configure environment variables (optional)

|Variable|Description|Default|
|-|-|-|
|`CAREERBRIDGE_JWT_SECRET`|HS256 signing key for JWT access tokens|`dev-local-secret-change-in-prod`|

```bash
export CAREERBRIDGE_JWT_SECRET="replace-with-a-strong-random-secret"
```

### 4. Build the frontend

```bash
cd frontend
npm install
npm run build
cd ..
```

### 5. Run the application

From the repository root:

```bash
uvicorn backend.app.main:app --reload
```

* **Web App:** `http://127.0.0.1:8000`
* **Swagger API Docs:** `http://127.0.0.1:8000/docs`
* **OpenAPI Schema:** `http://127.0.0.1:8000/openapi.json`

### 6. Frontend development mode (optional)

```bash
cd frontend
npm run dev
```

Runs Vite with hot reload at `http://localhost:5173`.

### Default local admin account

On first startup, `init_users_table()` seeds a local admin account hashed with `bcrypt`:

* **Email:** `admin@careerbridge.local`
* **Password:** `admin123`

> Change the default secret and admin credentials before any non-local deployment.

## API overview

Protected endpoints expect a Bearer JWT header:

```http
Authorization: Bearer <access_token>
```

### System and benchmarks

|Method|Endpoint|Auth|Description|
|-|-|-|-|
|`GET`|`/health`|Public|Service status, indexed job count, model info, and Skill Graph stats|
|`GET`|`/benchmarks`|Public|Evaluation metrics (`Recall@10`, `nDCG@5`, `MRR`) from `docs/benchmarks.json`|

### Authentication and profile

|Method|Endpoint|Auth|Description|
|-|-|-|-|
|`POST`|`/auth/register`|Public|Register a candidate account (`role: "user"`) and return a JWT|
|`POST`|`/auth/login`|Public|Authenticate and return JWT + user profile (including `saved_skills` and `resume_filename`)|
|`GET`|`/auth/me`|User|Fetch the authenticated user's profile|
|`PUT`|`/auth/me/skills`|User|Persist comma-separated `saved_skills` to the user profile|
|`GET`|`/auth/me/resume`|User|Download the user's saved PDF resume (`application/pdf`)|
|`DELETE`|`/auth/me/resume`|User|Delete the saved PDF from disk and clear DB metadata|

### ML, XAI, and resume pipeline

|Method|Endpoint|Auth|Description|
|-|-|-|-|
|`POST`|`/resume/upload`|Optional|Multipart PDF upload; extracts approved skills, proposes new terms to `pending`, and saves/replaces the file on disk when signed in|
|`POST`|`/recommend`|Public|Hybrid BM25 + FAISS + RRF search returning ranked jobs with score breakdowns and matched/missing skills|
|`POST`|`/skills/adjacent`|Public|Infer adjacent skills using NetworkX co-occurrence weights|
|`POST`|`/skills/pivot`|Public|Recommend missing bridge skills for a target role|
|`POST`|`/fairness/audit`|Public|Run counterfactual ranking invariance audit with optional blind PII redaction|
|`POST`|`/assistant/ask`|Public|Local RAG Q&A grounded in retrieved top-k jobs and Skill Graph adjacency|

### Jobs catalog and admin operations

|Method|Endpoint|Auth|Description|
|-|-|-|-|
|`GET`|`/jobs`|Public|Paginated, filterable job catalog (`search`, `limit`, `offset`)|
|`POST`|`/jobs`|Admin|Create a new job posting and propose extracted terms to `skills_vocab` (`pending`)|
|`PUT`|`/jobs/{job_id}`|Admin|Update an existing job posting|
|`DELETE`|`/jobs/{job_id}`|Admin|Delete a job posting by ID|
|`POST`|`/admin/rebuild-index`|Admin|Rebuild `models/jobs.faiss` and hot-reload `HybridRanker` and `SkillGraph`|
|`GET`|`/admin/skills/pending`|Admin|List newly discovered candidate skills awaiting admin decision|
|`POST`|`/admin/skills/{skill_name}/decision`|Admin|Set a pending skill's status to `approved` or `ignored`|

## Prototype validation

The full end-to-end workflow has been tested across both the React SPA and FastAPI endpoints:

* JWT registration, login, session restore, and role-gated admin routes (`401`/`403` enforcement).
* PDF resume upload, automatic skill extraction, instant job matching, persistence across logout/login, replace/download, and disk cleanup on delete.
* Hybrid retrieval (`BM25` + `FAISS` + `RRF`), Skill Graph adjacency and pivot generation, and offline benchmark visualization.
* Counterfactual fairness audits comparing unredacted vs. blind-redacted resumes.
* Dynamic `skills_vocab` harvesting into `pending` followed by admin **Approve / Ignore** decisions.

## Limitations

This is a feature-frozen academic prototype.

* Local SQLite and filesystem storage are intended for single-node local demos, not multi-tenant cloud traffic.
* Candidate term extraction in `skills_vocab` uses lightweight heuristics and relies on human-in-the-loop admin review.
* RAG responses fall back to deterministic templates when a local Ollama model is not running.
* Blind PII redaction covers common name/gender/pronoun patterns and is not an exhaustive anonymization engine.

## Roadmap

* [ ] **Cross-encoder reranking:** Add a second-stage reranker after RRF fusion to improve top-5 precision
* [ ] **User-facing job filters:** Expose location, experience, and source filters directly inside `MatcherTab`
* [ ] **Skill Graph visualization:** Render an interactive graph view in `PivotTab` alongside the tabular rankings
* [ ] **Cloud deployment:** Migrate SQLite to PostgreSQL and local resume storage to object storage (S3/Azure Blob)
* [ ] **Automated tests:** Add pytest and Playwright CI checks covering auth, RBAC, and fairness regression thresholds

## Disclaimer

CareerBridge XAI is an AI-assisted prototype built for research, learning, and academic demonstration. Match scores, career-pivot suggestions, and fairness audit outputs should be treated as decision support rather than definitive hiring or career conclusions.

## Repository note

Uploaded user resumes (`data/resumes/`), local environment secrets, credentials, and generated build artifacts are excluded from version control.