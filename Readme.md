# ⚡ Kinetix

An autonomous distributed ML pipeline orchestrator. Drop in any CSV — Kinetix analyzes it, designs an optimal ML pipeline using an LLM, and executes distributed training across workers. Zero configuration required.

## Demo

**AutoML on Titanic** — 81.56% accuracy, classification, LLM-designed pipeline  
**AutoML on House Prices** — R² 0.8944, regression, 81 columns, zero config

## Architecture

```
CSV Upload
    ↓
LLM Analysis (Llama 3.3 via Groq)
    ↓ target, problem type, encode/scale/drop strategy
DAG Engine (topological sort + cycle detection)
    ↓
Scheduler (dependency-aware orchestration)
    ↓
Redis Broker (producer-consumer queue)
    ↓
Workers (distributed execution)
    ↓
FastAPI REST API + React Dashboard
```

## Features

- **Autonomous AutoML** — LLM analyzes any CSV and designs the preprocessing + training strategy
- **DAG-based orchestration** — tasks execute in dependency order with cycle detection
- **Distributed workers** — multiple workers pull from Redis queue independently  
- **Natural language pipelines** — describe a workflow in English, get a running pipeline
- **REST API** — submit pipelines, poll run status, fetch results
- **CLI** — `kinetix run`, `kinetix status`, `kinetix generate`
- **React dashboard** — live task status polling, AutoML results with feature importance

## Tech Stack

**Backend:** Python, FastAPI, Redis, scikit-learn, pandas, LangChain-free LLM (Groq/Llama 3.3)  
**Frontend:** React, Vite, Axios  
**Infrastructure:** Redis pub/sub, background threads, REST

## Project Structure

```
kinetix/
├── kinetix/
│   ├── dag.py          # Task + DAG classes, topological sort, cycle detection
│   ├── broker.py       # Redis queue, status tracking, result storage
│   ├── worker.py       # Function registry, distributed task execution
│   ├── scheduler.py    # Dependency-aware DAG orchestration
│   ├── server.py       # FastAPI REST API
│   ├── cli.py          # Click CLI
│   ├── llm.py          # LLM pipeline generation + dataset analysis
│   └── automl.py       # Preprocessing, training, evaluation
├── kinetix-dashboard/  # React frontend
├── pipelines/          # YAML pipeline definitions
├── scripts/            # Server + worker entrypoints
└── tests/              # Component tests
```

## Quickstart

### Prerequisites
- Python 3.10+
- Node.js 18+
- Redis running on localhost:6379
- Groq API key (free at console.groq.com)

### Setup

```bash
# Clone
git clone https://github.com/<your-username>/kinetix.git
cd kinetix

# Backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e .

# Environment
cp .env.example .env
# Add your GROQ_API_KEY to .env

# Frontend
cd kinetix-dashboard
npm install
```

### Run

```bash
# Terminal 1 — Redis
redis-server

# Terminal 2 — Backend
python scripts/start_server.py

# Terminal 3 — Worker
python scripts/run_worker.py

# Terminal 4 — Dashboard
cd kinetix-dashboard && npm run dev
```

Open http://localhost:5173

### CLI

```bash
# Generate a pipeline from natural language
kinetix generate "load data, preprocess, train a classifier, evaluate"

# Run a pipeline
kinetix run pipelines/ml_pipeline.yaml

# Check run status
kinetix status <run_id>
```

### AutoML

1. Open http://localhost:5173/automl
2. Upload any CSV
3. Review LLM-generated strategy
4. Click Train Model
5. Get accuracy, precision, recall, F1, feature importance

## How It Works

### DAG Engine
Tasks and their dependencies are modeled as a Directed Acyclic Graph. Kahn's algorithm computes a valid topological execution order and detects cycles at submission time.

### Broker
Redis lists serve as the task queue (LPUSH/BRPOP). Task states (PENDING → RUNNING → SUCCESS/FAILED) are stored in Redis hashes. Results are stored as JSON strings.

### Scheduler
Polls Redis every 500ms. Only enqueues a task when all its dependencies are SUCCESS. Propagates failures downstream — if a task fails, all dependents are marked FAILED without executing.

### AutoML Pipeline
1. `analyze_data()` — extracts column metadata, dtypes, null counts, sample values
2. LLM receives the summary and returns a JSON strategy (target, problem type, which columns to drop/encode/scale)
3. `preprocess()` — applies the strategy: null imputation, label encoding, standard scaling, train/test split
4. `train()` — fits RandomForest (classifier or regressor based on problem type)
5. `evaluate()` — computes metrics + feature importance, returns full results

## Results on Standard Datasets

| Dataset | Problem | Accuracy / R² | Key Features |
|---------|---------|---------------|--------------|
| Titanic | Classification | 81.56% accuracy | Sex, Fare, Age |
| House Prices | Regression | R² = 0.8944 | OverallQual, GrLivArea |

## Known Limitations & Future Work

- Workers don't have crash recovery (dead letter queue would fix this)
- Scheduler uses polling — WebSocket-based push would reduce latency
- AutoML supports RandomForest only — XGBoost, LightGBM would improve scores
- No authentication on API endpoints
- Pipeline configs are in-memory — a database would enable run history