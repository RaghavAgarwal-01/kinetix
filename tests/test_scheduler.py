# tests/test_scheduler.py
from kinetix.dag import DAG, Task
from kinetix.scheduler import Scheduler

dag = DAG("ml_pipeline")
dag.add_task(Task("load_data",  None, dependencies=[]))
dag.add_task(Task("preprocess", None, dependencies=["load_data"]))
dag.add_task(Task("train",      None, dependencies=["preprocess"]))
dag.add_task(Task("evaluate",   None, dependencies=["train"]))

payloads = {
    "load_data":  {"file": "dataset.csv"},
    "preprocess": {"rows": 500},
    "train":      {"clean_rows": 480},
    "evaluate":   {"accuracy": 0.91},
}

scheduler = Scheduler(dag)
run_id = scheduler.run(payloads)