# kinetix/worker.py
import traceback
from kinetix.broker import Broker

class Worker:
    def __init__(self, registry: dict, broker: Broker = None, worker_id: str = "worker-1"):
        self.registry = registry   # task_name → callable
        self.broker = broker or Broker()
        self.worker_id = worker_id
        self.running = False

    def start(self):
        """Main loop — keeps pulling and executing tasks."""
        print(f"[{self.worker_id}] Started. Waiting for tasks...")
        self.running = True

        while self.running:
            message = self.broker.dequeue(timeout=5)

            if message is None:
                # timeout — nothing in queue, loop again
                print(f"[{self.worker_id}] Queue empty, waiting...")
                continue

            self.handle(message)

    def handle(self, message: dict):
        run_id    = message["run_id"]
        task_name = message["task_name"]
        payload   = message["payload"]

        print(f"[{self.worker_id}] Picked up '{task_name}' (run: {run_id[:8]}...)")

        # Mark as running
        self.broker.set_running(run_id, task_name)

        # Look up the function
        func = self.registry.get(task_name)
        if func is None:
            error = f"No function registered for task '{task_name}'"
            print(f"[{self.worker_id}] FAILED — {error}")
            self.broker.set_failed(run_id, task_name, error)
            return

        # Execute it
        try:
            result = func(**payload)   # payload is a dict → unpacked as kwargs
            print(f"[{self.worker_id}] SUCCESS — '{task_name}'")
            self.broker.set_success(run_id, task_name, result)
        except Exception as e:
            error = traceback.format_exc()
            print(f"[{self.worker_id}] FAILED — '{task_name}'\n{error}")
            self.broker.set_failed(run_id, task_name, str(e))

    def stop(self):
        self.running = False