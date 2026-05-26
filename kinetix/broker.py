import redis
import json
import uuid
from enum import Enum

class TaskStatus(Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    FAILED  = "FAILED"

class Broker:
    def __init__(self, host="localhost", port=6379, db=0):
        self.r = redis.Redis(host=host, port=port, db=db, decode_responses=True)
        # decode_responses=True means Redis returns strings, not bytes
    
    # ── Queue operations ──────────────────────────────────────────

    def enqueue(self, run_id: str, task_name: str, payload: dict):
        """Push a task onto the queue."""
        message = json.dumps({
            "run_id": run_id,
            "task_name": task_name,
            "payload": payload
        })
        self.r.lpush("kinetix:task_queue", message)
        self._set_status(run_id, task_name, TaskStatus.PENDING)

    def dequeue(self, timeout=10):
        """Blocking pop — waits up to `timeout` seconds for a task."""
        result = self.r.brpop("kinetix:task_queue", timeout=timeout)
        if result is None:
            return None  # timeout, nothing in queue
        _, message = result  # brpop returns (queue_name, value)
        return json.loads(message)

    # ── Status tracking ───────────────────────────────────────────

    def _set_status(self, run_id: str, task_name: str, status: TaskStatus):
        key = f"kinetix:status:{run_id}"
        self.r.hset(key, task_name, status.value)

    def get_status(self, run_id: str, task_name: str) -> str:
        key = f"kinetix:status:{run_id}"
        return self.r.hget(key, task_name)

    def get_all_statuses(self, run_id: str) -> dict:
        key = f"kinetix:status:{run_id}"
        return self.r.hgetall(key)

    def set_running(self, run_id: str, task_name: str):
        self._set_status(run_id, task_name, TaskStatus.RUNNING)

    def set_success(self, run_id: str, task_name: str, result=None):
        self._set_status(run_id, task_name, TaskStatus.SUCCESS)
        if result is not None:
            self.r.set(f"kinetix:result:{run_id}:{task_name}", json.dumps(result))

    def set_failed(self, run_id: str, task_name: str, error: str):
        self._set_status(run_id, task_name, TaskStatus.FAILED)
        self.r.set(f"kinetix:result:{run_id}:{task_name}", json.dumps({"error": error}))

    def get_result(self, run_id: str, task_name: str):
        raw = self.r.get(f"kinetix:result:{run_id}:{task_name}")
        return json.loads(raw) if raw else None