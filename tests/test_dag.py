from kinetix.dag import Task, DAG

def load():   print("Loading data")
def clean():  print("Cleaning data")
def train():  print("Training model")
def eval():   print("Evaluating")

dag = DAG("ml_pipeline")
dag.add_task(Task("load",  load,  dependencies=[]))
dag.add_task(Task("clean", clean, dependencies=["load"]))
dag.add_task(Task("train", train, dependencies=["clean"]))
dag.add_task(Task("eval",  eval,  dependencies=["train"]))

order = dag.topological_sort()
print("Execution order:", order)
# Expected: ['load', 'clean', 'train', 'eval']
dag2 = DAG("bad_pipeline")
dag2.add_task(Task("a", load, dependencies=["b"]))
dag2.add_task(Task("b", clean, dependencies=["a"]))

try:
    dag2.topological_sort()
except ValueError as e:
    print("Caught:", e)
# Expected: Caught: Cycle detected in DAG — invalid pipeline