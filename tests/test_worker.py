# tests/test_worker.py
import uuid
from kinetix.broker import Broker
from kinetix.worker import Worker

broker = Broker()

# Define some real task functions
def load_data(file: str):
    print(f"  → Loading from {file}")
    return {"rows": 500, "cols": 12}

def preprocess(rows: int, cols: int):
    print(f"  → Preprocessing {rows} rows, {cols} cols")
    return {"clean_rows": 480}

def exploding_task():
    raise RuntimeError("Something went wrong!")

# Build registry
registry = {
    "load_data": load_data,
    "preprocess": preprocess,
    "exploding_task": exploding_task,
}

worker = Worker(registry=registry, broker=broker, worker_id="test-worker")
run_id = str(uuid.uuid4())

# Enqueue 3 tasks manually
broker.enqueue(run_id, "load_data",      {"file": "dataset.csv"})
broker.enqueue(run_id, "preprocess",     {"rows": 500, "cols": 12})
broker.enqueue(run_id, "exploding_task", {})

# Process all 3 manually (without the infinite loop)
for _ in range(3):
    msg = broker.dequeue(timeout=2)
    if msg:
        worker.handle(msg)

print("\nFinal statuses:", broker.get_all_statuses(run_id))