# Eval Platform

Hybrid human + AI evaluation and annotation platform for LLM / AI application outputs.

Upload datasets, generate rubrics with an LLM, route items through a hybrid pipeline (LLM-as-judge → human annotators), and monitor agreement, reliability, and automation-bias drift from one dashboard.

---

## Architecture

```mermaid
graph TD
    subgraph Frontend ["Frontend (Next.js)"]
        UI_Home[Home]
        UI_Dashboard[Dashboard]
        UI_Project[Project setup]
        UI_Annotate[Annotation workbench]
        UI_Results[Run results]
    end

    subgraph Backend ["Backend (FastAPI)"]
        API[REST API]
        subgraph Services
            RubricGen[Rubric generator]
            LLMJudge[LLM judge]
            Router[Routing policy]
            Aggregation[Aggregation + IRR]
            GoldCanary[Gold / canary]
            Insights[Insight summarizer]
            Exporter[Export service]
        end
        subgraph Providers
            LLMProv[LLM provider\nAnthropic / OpenAI stub / Mock]
            HumanProv[Human eval provider\nProlific / Mock]
        end
        Auth[Auth + audit log]
    end

    subgraph Infra
        PG[(Postgres)]
        Redis[(Redis)]
        Minio[(MinIO / S3)]
    end

    subgraph Prompts ["Prompts (versioned)"]
        P1[rubric_generator/v1]
        P2[llm_judge/v1]
        P3[guideline_generator/v1]
        P4[insight_summarizer/v1]
        P5[disagreement_explainer/v1]
    end

    UI_Dashboard --> API
    UI_Annotate --> API
    UI_Project --> API
    UI_Results --> API
    API --> Services
    Services --> Providers
    Services --> PG
    Services --> Redis
    Services --> Minio
    LLMProv --> Prompts
```

---

## Quick start

```bash
# 1. Copy env and fill in API keys (or leave OFFLINE_MODE=true for demo)
cp .env.example .env

# 2. Start infrastructure
docker compose up -d postgres redis minio

# 3. Run migrations
cd backend
pip install -e ".[dev]"
alembic upgrade head

# 4. Seed demo data (50 items, rubric, run, annotations, insight report)
python -m scripts.seed_demo

# 5. Start backend
uvicorn app.main:app --reload --port 8000

# 6. Start frontend (separate terminal)
cd ../frontend
npm install
npm run dev
```

Open http://localhost:3000 — the demo dashboard is live without any API keys.

---

## Environment variables

| Variable | Default | Description |
|---|---|---|
| `APP_ENV` | `development` | Environment name |
| `DATABASE_URL` | `postgresql+psycopg://...` | Postgres connection string |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis connection string |
| `S3_ENDPOINT_URL` | `http://localhost:9000` | MinIO / S3 endpoint |
| `S3_ACCESS_KEY` | `minioadmin` | S3 access key |
| `S3_SECRET_KEY` | `minioadmin` | S3 secret key |
| `S3_BUCKET` | `eval-platform` | S3 bucket name |
| `ANTHROPIC_API_KEY` | _(empty)_ | Anthropic API key — required for live LLM calls |
| `OPENAI_API_KEY` | _(empty)_ | OpenAI API key — stub only |
| `PROLIFIC_API_KEY` | _(empty)_ | Prolific API key — required when `ENABLE_PROLIFIC=true` |
| `PROLIFIC_WEBHOOK_SECRET` | _(empty)_ | Prolific webhook HMAC secret |
| `JWT_SIGNING_SECRET` | `change-me` | HS256 JWT signing secret — change in production |
| `AUTH_SECRET` | `change-me` | Auth session secret |
| `NEXTAUTH_URL` | `http://localhost:3000` | Frontend base URL |
| `NEXT_PUBLIC_API_BASE_URL` | `http://localhost:8000` | Backend URL visible to browser |
| `OFFLINE_MODE` | `true` | Use mock LLM + human providers (no external calls) |
| `ENABLE_PROLIFIC` | `false` | Enable Prolific integration |

---

## Project structure

```
eval-platform/
├── backend/
│   ├── app/
│   │   ├── api/routes/          # FastAPI route handlers
│   │   ├── core/                # Config, auth middleware
│   │   ├── db/                  # SQLAlchemy session + base
│   │   ├── models/              # ORM models (core, datasets, rubrics, evaluation, analytics)
│   │   ├── providers/
│   │   │   ├── llm/             # Anthropic, OpenAI stub, Mock
│   │   │   └── human_eval/      # Prolific, Mock, MTurk stub
│   │   ├── schemas/             # Pydantic v2 request/response schemas
│   │   └── services/
│   │       ├── aggregation/     # IRR metrics, drift detection, annotator quality
│   │       ├── datasets/        # CSV/JSONL/Parquet parser
│   │       ├── evaluation/      # LLM judge, routing policy
│   │       ├── gold/            # Gold items, adversarial canaries
│   │       └── rubrics/         # Rubric + guideline generation
│   ├── alembic/                 # Database migrations
│   ├── prompts/                 # Versioned prompt templates + JSON schemas
│   │   ├── llm_judge/
│   │   ├── rubric_generator/
│   │   ├── guideline_generator/
│   │   ├── insight_summarizer/
│   │   └── disagreement_explainer/
│   └── scripts/
│       └── seed_demo.py         # Full demo seed (50 items, rubric, run, annotations)
├── frontend/
│   └── src/
│       ├── app/                 # Next.js App Router pages
│       │   ├── dashboard/       # Main dashboard
│       │   ├── projects/[id]/   # Dataset upload + rubric editor + run creation
│       │   ├── runs/[id]/results/ # Per-run metrics + exports
│       │   └── annotate/[token]/ # Annotation workbench (Guarded Pre-Fill)
│       ├── features/            # Feature components
│       │   ├── annotation/      # AnnotationWorkbench, AnnotationPreview
│       │   ├── dashboard/       # DashboardView
│       │   ├── datasets/        # DatasetUploader
│       │   ├── rubrics/         # RubricEditor
│       │   └── runs/            # EvalRunManager
│       └── lib/
│           ├── api/             # Typed API clients
│           └── schemas/         # Zod schemas
└── infra/
    └── docker-compose.yml
```

---

## Key features

### Guarded Pre-Fill (automation-bias protection)

Three presentation modes per criterion, configurable per rubric:

- **pre_fill** — LLM answer shown up-front. Accepting requires a ≥10-char rationale. Default for objective criteria with confidence ≥ 0.85.
- **commit_first** — Human scores first, then LLM answer revealed. Both labels stored. Default for subjective criteria.
- **blind** — No LLM answer shown. Default for low-confidence items and the rolling 10% control slice.

Drift monitoring compares pre-filled vs blind label distributions (KL divergence). If pre-fill drifts toward the LLM distribution beyond threshold, an alert fires and the blind rate auto-increases for that criterion.

Adversarial canary items (intentionally mislabeled by the LLM) are injected into gold sets. Annotators who confirm canaries at high rates are flagged for automation bias.

### Hybrid pipeline

1. LLM-as-judge scores every item (claude-haiku-4-5 for bulk, claude-opus-4-7 for rubric generation and insight summaries)
2. Routing policy sends items to humans when: confidence < threshold, any criterion fails, random calibration slice, or disagreement predicted
3. Human annotations collected via Prolific (or Mock provider for local dev)
4. Aggregation: majority vote, mean, Krippendorff's alpha, Cohen's kappa, Spearman rho
5. LLM-generated insight report summarizes failure modes and recommended actions

### Exports

- CSV, JSONL, PDF report — available at `/api/runs/{id}/export/{format}`

---

## Running tests

```bash
# Backend
cd backend
pytest tests/ -q

# Frontend e2e (requires running dev server)
cd frontend
npx playwright test --reporter=list
```

---

## Adding a new LLM provider

Implement `LLMProvider` from `app/providers/llm/base.py` and register it in `app/providers/llm/factory.py`.

## Adding a new human eval provider

Implement `HumanEvalProvider` from `app/providers/human_eval/base.py` and register it in `app/providers/human_eval/factory.py`.
