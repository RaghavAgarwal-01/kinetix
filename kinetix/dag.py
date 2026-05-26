from dataclasses import dataclass, field
from typing import Callable, List, Any

@dataclass
class Task:
    name: str
    func: Callable
    dependencies: List[str] = field(default_factory=list)
    # default_factory=list means each Task gets its OWN empty list
    # if you wrote dependencies=[] you'd share one list across all instances (Python gotcha)
class DAG:
    def __init__(self, name: str):
        self.name = name
        self.tasks: dict[str, Task] = {}  # name → Task

    def add_task(self, task: Task):
        self.tasks[task.name] = task

    def topological_sort(self) -> List[str]:
        # Step 1: compute in-degrees
        in_degree = {name: 0 for name in self.tasks}
        
        for task in self.tasks.values():
            for dep in task.dependencies:
                if dep not in self.tasks:
                    raise ValueError(f"Unknown dependency: '{dep}' in task '{task.name}'")
                in_degree[task.name] += 1
        
        # Step 2: queue starts with all zero in-degree nodes
        from collections import deque
        queue = deque([name for name, deg in in_degree.items() if deg == 0])
        order = []

        # Step 3: Kahn's algorithm
        while queue:
            node = queue.popleft()
            order.append(node)

            # find all tasks that depend on this node
            for task in self.tasks.values():
                if node in task.dependencies:
                    in_degree[task.name] -= 1
                    if in_degree[task.name] == 0:
                        queue.append(task.name)

        # Step 4: cycle detection
        if len(order) != len(self.tasks):
            raise ValueError("Cycle detected in DAG — invalid pipeline")

        return order