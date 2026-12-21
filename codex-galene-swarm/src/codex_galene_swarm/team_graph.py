from .team_task import BoardTask


def validate_board(tasks: list[dict], known_agent_ids: set[str]) -> tuple[BoardTask, ...]:
    if not isinstance(tasks, list) or not tasks or len(tasks) > 256:
        raise ValueError("Invalid task list")

    parsed = []
    seen_ids = set()
    for item in tasks:
        bt = BoardTask.from_dict(item)
        if bt.task_id in seen_ids:
            raise ValueError(f"Duplicate task_id: {bt.task_id}")
        seen_ids.add(bt.task_id)
        if bt.agent_id not in known_agent_ids:
            raise ValueError(f"Unknown agent_id: {bt.agent_id}")
        if len(set(bt.depends_on)) != len(bt.depends_on):
            raise ValueError(f"Duplicate dependency in {bt.task_id}")
        if bt.task_id in bt.depends_on:
            raise ValueError(f"Self dependency in {bt.task_id}")
        for dep in bt.depends_on:
            if dep not in seen_ids and dep not in [t.task_id for t in parsed]:
                pass
        parsed.append(bt)

    all_ids = {bt.task_id for bt in parsed}
    for bt in parsed:
        for dep in bt.depends_on:
            if dep not in all_ids:
                raise ValueError(f"Unknown dependency: {dep}")

    indegree = {bt.task_id: 0 for bt in parsed}
    dependents = {bt.task_id: [] for bt in parsed}
    for bt in parsed:
        for dep in bt.depends_on:
            indegree[bt.task_id] += 1
            dependents[dep].append(bt.task_id)

    queue = [tid for tid in indegree if indegree[tid] == 0]
    visited = 0
    while queue:
        current = queue.pop(0)
        visited += 1
        for next_id in dependents[current]:
            indegree[next_id] -= 1
            if indegree[next_id] == 0:
                queue.append(next_id)

    if visited != len(parsed):
        raise ValueError("Cycle detected")

    return tuple(parsed)