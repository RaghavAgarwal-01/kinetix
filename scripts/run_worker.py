# scripts/run_worker.py  (create this file)
from kinetix.broker import Broker
from kinetix.worker import Worker

def load_data(file: str):
    print(f"  → Loading {file}")
    return {"rows": 500}

def preprocess(rows: int):
    print(f"  → Preprocessing {rows} rows")
    return {"clean_rows": 480}

def train(clean_rows: int):
    print(f"  → Training on {clean_rows} rows")
    return {"accuracy": 0.91}

def evaluate(accuracy: float):
    print(f"  → Accuracy: {accuracy}")
    return {"passed": accuracy > 0.8}

registry = {
    "load_data":   load_data,
    "preprocess":  preprocess,
    "train":       train,
    "evaluate":    evaluate,
}

worker = Worker(registry=registry, worker_id="worker-1")
worker.start()   # blocking loop