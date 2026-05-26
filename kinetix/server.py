# kinetix/server.py
import threading
import uuid
import shutil
import os
from fastapi import FastAPI, HTTPException,UploadFile, File
from pydantic import BaseModel
from typing import Optional
from kinetix.dag import DAG, Task
from kinetix.broker import Broker
from kinetix.scheduler import Scheduler
from kinetix.worker import Worker
from kinetix.llm import generate_pipeline,analyze_and_strategize
from fastapi.middleware.cors import CORSMiddleware
from kinetix.automl import analyze_data, preprocess, train, evaluate
app = FastAPI(title="Kinetix", description="Distributed ML Pipeline Orchestrator")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)
broker = Broker()

# ── In-memory registries ──────────────────────────────────────────
DEFAULT_PAYLOADS = {
    "ml_pipeline": {
        "load_data":  {"file": "dataset.csv"},
        "preprocess": {"rows": 500},
        "train":      {"clean_rows": 480},
        "evaluate":   {"accuracy": 0.91},
    }
}
dag_registry: dict[str, DAG] = {}         # name → DAG
function_registry: dict[str, callable] = {} # task_name → callable

def register_dag(dag: DAG):
    dag_registry[dag.name] = dag
payload_registry: dict[str, dict] = {}
def register_payloads(pipeline_name: str, payloads: dict):
    payload_registry[pipeline_name] = payloads
def register_function(name: str, func):
    function_registry[name] = func

# ── Request / Response models ─────────────────────────────────────

class RunRequest(BaseModel):
    pipeline: str                          # name of registered DAG
    payloads: Optional[dict] = {}          # task_name → kwargs

class RunResponse(BaseModel):
    run_id: str
    pipeline: str
    status: str

# ── Endpoints ─────────────────────────────────────────────────────

@app.post("/pipelines/run", response_model=RunResponse)
def run_pipeline(req: RunRequest):
    dag = dag_registry.get(req.pipeline)
    if not dag:
        raise HTTPException(status_code=404, detail=f"Pipeline '{req.pipeline}' not found")

    run_id = str(uuid.uuid4())

    # Merge: request payloads override defaults
    defaults = payload_registry.get(req.pipeline, {})
    merged_payloads = {**defaults, **(req.payloads or {})}

    thread = threading.Thread(
        target=_run_with_id,
        args=(dag, merged_payloads, run_id),
        daemon=True
    )
    thread.start()

    return RunResponse(run_id=run_id, pipeline=req.pipeline, status="started")

def _run_with_id(dag: DAG, payloads: dict, run_id: str):
    """Wrapper so we can pass a pre-generated run_id to the scheduler."""
    scheduler = Scheduler(dag=dag, broker=broker)
    scheduler.run(payloads=payloads, run_id=run_id)

@app.get("/runs/{run_id}")
def get_run_status(run_id: str):
    statuses = broker.get_all_statuses(run_id)
    if not statuses:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found")
    return {"run_id": run_id, "tasks": statuses}

@app.get("/runs/{run_id}/result/{task_name}")
def get_task_result(run_id: str, task_name: str):
    result = broker.get_result(run_id, task_name)
    status = broker.get_status(run_id, task_name)
    if status is None:
        raise HTTPException(status_code=404, detail="Task not found in this run")
    return {"run_id": run_id, "task": task_name, "status": status, "result": result}

@app.get("/pipelines")
def list_pipelines():
    return {"pipelines": list(dag_registry.keys())}

@app.get("/health")
def health():
    return {"status": "ok"}

class GenerateRequest(BaseModel):
    prompt: str

@app.post("/pipelines/generate")
def generate(req: GenerateRequest):
    try:
        config = generate_pipeline(req.prompt)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    # Build and register the DAG automatically
    dag = DAG(config["name"])
    for task_config in config["tasks"]:
        func = function_registry.get(task_config["name"])
        if func is None:
            raise HTTPException(
                status_code=422,
                detail=f"Task '{task_config['name']}' has no registered function"
            )
        dag.add_task(Task(
            name=task_config["name"],
            func=func,
            dependencies=task_config.get("dependencies", [])
        ))
    register_dag(dag)

@app.get("/pipelines/{pipeline_name}")
def get_pipeline(pipeline_name: str):
    dag = dag_registry.get(pipeline_name)
    if not dag:
        raise HTTPException(status_code=404, detail="Pipeline not found")
    return {
        "name": pipeline_name,
        "tasks": [
            {"name": t.name, "dependencies": t.dependencies}
            for t in dag.tasks.values()
        ]
    }
    import yaml as _yaml
    return {
        "pipeline_name": config["name"],
        "config": config,
        "yaml": _yaml.dump(config, default_flow_style=False)
    }
@app.post("/automl/analyze")
async def automl_analyze(file: UploadFile = File(...)):
    """Upload a CSV, get back the LLM's ML strategy."""

    # Save uploaded file
    upload_path = f"data/upload_{uuid.uuid4().hex}.csv"
    os.makedirs("data", exist_ok=True)
    with open(upload_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    # Analyze
    summary  = analyze_data(upload_path)
    strategy = analyze_and_strategize(summary)
    strategy["csv_path"] = upload_path  # carry path forward

    return {
        "summary":  summary,
        "strategy": strategy
    }


@app.post("/automl/run")
def automl_run(payload: dict):
    """
    Given a strategy from /automl/analyze, run the full ML pipeline.
    payload = { strategy: {...} }
    """
    strategy = payload["strategy"]
    run_id   = str(uuid.uuid4())
    strategy["run_id"] = run_id

    csv_path = strategy["csv_path"]
    problem  = strategy["problem"]

    def run_pipeline():
        # These run sequentially in a thread — 
        # full Kinetix DAG wiring is overkill here since
        # data must pass between steps. We use the worker
        # pattern but in-process for the automl flow.
        try:
            broker.enqueue(run_id, "preprocess", {})
            broker.set_running(run_id, "preprocess")
            pre_result = preprocess(csv_path=csv_path, strategy=strategy)
            broker.set_success(run_id, "preprocess", pre_result)

            broker.enqueue(run_id, "train", {})
            broker.set_running(run_id, "train")
            train_result = train(run_id=run_id, problem=problem)
            broker.set_success(run_id, "train", train_result)

            broker.enqueue(run_id, "evaluate", {})
            broker.set_running(run_id, "evaluate")
            eval_result = evaluate(run_id=run_id, problem=problem)
            broker.set_success(run_id, "evaluate", eval_result)

        except Exception as e:
            import traceback
            broker.set_failed(run_id, "preprocess", traceback.format_exc())

    thread = threading.Thread(target=run_pipeline, daemon=True)
    thread.start()

    return {"run_id": run_id, "status": "started", "problem": problem}


@app.get("/automl/results/{run_id}")
def automl_results(run_id: str):
    """Get full results including metrics and feature importance."""
    statuses = broker.get_all_statuses(run_id)
    results  = {}

    for task in ["preprocess", "train", "evaluate"]:
        results[task] = broker.get_result(run_id, task)

    return {
        "run_id":   run_id,
        "statuses": statuses,
        "results":  results
    }