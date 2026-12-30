# ResolveIQ — AI-Powered Customer Support Intelligence Platform

ResolveIQ is a full-stack SaaS customer support intelligence platform that automates initial ticket triage using **traditional, explainable NLP and Machine Learning** (no external LLM dependency).

## Key Features (P0 Complete)

- **Role-Based Access Control (RBAC)**: JWT authentication with backend-enforced permissions for `admin`, `manager`, `agent`, and `analyst`.
- **Ticket Management System**: Create, search, filter (category, priority, sentiment, status, agent), sort, paginate, assign, change status, post internal notes, and inspect full audit history.
- **CSV Dataset Ingestion**: Upload CSV files with preview, validation, deduplication, PII masking, language detection, error reporting, and optional automatic AI prediction.
- **AI Ticket Triage Engine**: Local TF-IDF + scikit-learn models (`Logistic Regression` / `Random Forest`) trained and benchmarked against `Multinomial Naive Bayes` and `Linear SVM` for **Category** and **Priority** prediction, with confidence bands and feature-level explanations.
- **Sentiment Intelligence**: VADER sentiment analysis (`Positive`, `Neutral`, `Negative`) with compound/pos/neu/neg scores and unsupported language flagging.
- **Named Entity Recognition & PII Masking**: Extracts `EMAIL`, `PHONE`, `IDENTIFIER`, `DATE`, `AMOUNT`, `PRODUCT`, `ORGANIZATION`, `LOCATION`, and `PERSON` with inline highlights and analyst-role redaction.
- **Similar Ticket Discovery**: TF-IDF + Cosine Similarity retrieval against actual historical tickets in the database.
- **Human-in-the-Loop Feedback**: Agents can accept or override AI suggestions; original predictions are preserved unchanged for audit and future evaluation.
- **Live Analytics Dashboard**: Real Recharts visualizations aggregated directly from database records, plus CSV export.
- **Model Intelligence Page**: Displays active model metadata, held-out comparison metrics, confusion matrix heatmap, and human agreement stats.

## Tech Stack

- **Frontend**: Next.js 15, TypeScript, Tailwind CSS, Recharts, Lucide Icons
- **Backend**: FastAPI, SQLAlchemy, Alembic, Pydantic v2, Python-JOSE (JWT), bcrypt
- **NLP / ML**: scikit-learn, VADER Sentiment, pandas, NumPy, joblib, Matplotlib
- **Database**: PostgreSQL (Neon managed PostgreSQL for production; SQLite supported for local dev)
- **Deployment**: Vercel (frontend) + Render Docker (backend) + Neon (PostgreSQL)

## Quick Start (Local Development)

### 1. Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

# Generate synthetic dataset, train & evaluate ML models, seed demo DB
set PYTHONPATH=.   # macOS/Linux: export PYTHONPATH=.
python -m app.ml.training.generate_dataset
python -m app.ml.training.train_models
python -m scripts.seed

# Start FastAPI server
uvicorn app.main:app --reload --port 8000
```

- Swagger API Docs: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

### 2. Frontend

```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

- Web App: http://localhost:3000

## Demo Workspace Credentials

| Role | Email | Password |
|---|---|---|
| Administrator | `admin@resolveiq.ai` | `Admin@123` |
| Support Manager | `manager@resolveiq.ai` | `Manager@123` |
| Support Agent | `agent@resolveiq.ai` | `Agent@123` |
| Support Agent 2 | `agent2@resolveiq.ai` | `Agent@123` |
| Analyst | `analyst@resolveiq.ai` | `Analyst@123` |

## Documentation

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- [docs/ML_EXPERIMENTS.md](docs/ML_EXPERIMENTS.md)
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)
- [docs/TESTING.md](docs/TESTING.md)
- [TASKS.md](TASKS.md)
