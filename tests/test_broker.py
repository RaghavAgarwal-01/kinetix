# tests/test_broker.py
from kinetix.broker import Broker, TaskStatus
import uuid

broker = Broker()
run_id = str(uuid.uuid4())

# Test enqueue + dequeue
broker.enqueue(run_id, "load_data", {"file": "data.csv"})
msg = broker.dequeue(timeout=2)

print("Dequeued:", msg)
assert msg["task_name"] == "load_data"
assert msg["run_id"] == run_id

# Test status transitions
broker.set_running(run_id, "load_data")
print("Status:", broker.get_status(run_id, "load_data"))  # RUNNING

broker.set_success(run_id, "load_data", result={"rows": 1000})
print("Status:", broker.get_status(run_id, "load_data"))  # SUCCESS
print("Result:", broker.get_result(run_id, "load_data"))  # {"rows": 1000}

print("All statuses:", broker.get_all_statuses(run_id))
print("Broker test passed.")