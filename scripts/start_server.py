# scripts/start_server.py
import uvicorn
from kinetix.server import app, register_dag, register_function
from kinetix.dag import DAG, Task
from kinetix.server import app, register_dag, register_function, register_payloads

# Define task functions
def load_data(file: str):
    return {"rows": 500}

def preprocess(rows: int):
    return {"clean_rows": 480}

def train(clean_rows: int):
    return {"accuracy": 0.91}

def evaluate(accuracy: float):
    return {"passed": accuracy > 0.8}

# Register functions (worker needs these)
for name, fn in [("load_data", load_data), ("preprocess", preprocess),
                  ("train", train), ("evaluate", evaluate)]:
    register_function(name, fn)

# Register DAG
dag = DAG("ml_pipeline")
dag.add_task(Task("load_data",  load_data,  dependencies=[]))
dag.add_task(Task("preprocess", preprocess, dependencies=["load_data"]))
dag.add_task(Task("train",      train,      dependencies=["preprocess"]))
dag.add_task(Task("evaluate",   evaluate,   dependencies=["train"]))

register_dag(dag)


register_payloads("ml_pipeline", {
    "load_data":  {"file": "dataset.csv"},
    "preprocess": {"rows": 500},
    "train":      {"clean_rows": 480},
    "evaluate":   {"accuracy": 0.91},
})
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)