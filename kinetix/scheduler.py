# kinetix/scheduler.py
import uuid
import time
from kinetix.dag import DAG
from kinetix.broker import Broker, TaskStatus

class Scheduler:
    def __init__(self, dag: DAG, broker: Broker = None):
        self.dag = dag
        self.broker = broker or Broker()

    def run(self, payloads: dict = None, run_id: str = None) -> str:
        payloads = payloads or {}
        run_id = run_id or str(uuid.uuid4())   # use provided or generate new

        print(f"[Scheduler] Starting run {run_id[:8]}... for DAG '{self.dag.name}'")

        # Get valid execution order (cycle detection happens here)
        order = self.dag.topological_sort()
        print(f"[Scheduler] Execution order: {order}")

        enqueued = set()    # tasks already pushed to queue
        completed = set()   # tasks that hit SUCCESS
        failed = set()      # tasks that hit FAILED

        while len(completed) + len(failed) < len(order):
            for task_name in order:
                if task_name in enqueued:
                    continue  # already sent, skip

                task = self.dag.tasks[task_name]

                # Check if any dependency failed — skip this task
                if any(dep in failed for dep in task.dependencies):
                    print(f"[Scheduler] Skipping '{task_name}' — dependency failed")
                    failed.add(task_name)
                    continue

                # Check if all dependencies succeeded
                deps_done = all(dep in completed for dep in task.dependencies)
                if not deps_done:
                    continue  # not ready yet

                # Enqueue it
                payload = payloads.get(task_name, {})
                self.broker.enqueue(run_id, task_name, payload)
                enqueued.add(task_name)
                print(f"[Scheduler] Enqueued '{task_name}'")

            # Poll statuses of enqueued tasks
            for task_name in list(enqueued):
                if task_name in completed or task_name in failed:
                    continue
                status = self.broker.get_status(run_id, task_name)
                if status == TaskStatus.SUCCESS.value:
                    completed.add(task_name)
                    print(f"[Scheduler] '{task_name}' completed")
                elif status == TaskStatus.FAILED.value:
                    failed.add(task_name)
                    print(f"[Scheduler] '{task_name}' failed")

            time.sleep(0.5)  # poll every 500ms

        print(f"\n[Scheduler] Run complete.")
        print(f"  Succeeded: {completed}")
        print(f"  Failed:    {failed}")
        return run_id