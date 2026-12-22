```python
def schedule(tasks, capacity):
    if not tasks:
        return {"jobs": [], "makespan": 0}

    if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity <= 0:
        raise ValueError("capacity must be a positive integer")

    durations = {}
    units_map = {}
    deps_map = {}

    for task in tasks:
        tid = task["id"]
        if tid in durations:
            raise ValueError("duplicate id")
        durations[tid] = task["duration"]
        units_map[tid] = task["units"]
        deps_map[tid] = list(task["deps"])

    for tid in durations:
        duration = durations[tid]
        units = units_map[tid]
        if isinstance(duration, bool) or not isinstance(duration, int) or duration <= 0:
            raise ValueError("duration must be a positive integer")
        if isinstance(units, bool) or not isinstance(units, int) or units <= 0:
            raise ValueError("units must be a positive integer")
        if units > capacity:
            raise ValueError("units exceeds capacity")

    for tid, deps in deps_map.items():
        for dep in deps:
            if dep not in durations:
                raise ValueError("unknown dependency")

    unique_deps = {tid: set(deps) for tid, deps in deps_map.items()}
    dependents = {tid: [] for tid in durations}
    indegree = {}
    for tid, ds in unique_deps.items():
        indegree[tid] = len(ds)
        for dep in ds:
            dependents[dep].append(tid)

    queue = [tid for tid, deg in indegree.items() if deg == 0]
    processed = 0
    while queue:
        cur = queue.pop()
        processed += 1
        for nxt in dependents[cur]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                queue.append(nxt)

    if processed != len(durations):
        raise ValueError("cycle dependency")

    time = 0
    available = capacity
    running = []
    started = set()
    completed = set()
    result = {}

    while len(completed) < len(durations):
        still_running = []
        for end, tid, u in running:
            if end <= time:
                completed.add(tid)
                available += u
            else:
                still_running.append((end, tid, u))
        running = still_running

        ready = [
            tid
            for tid in sorted(durations)
            if tid not in started and all(dep in completed for dep in unique_deps[tid])
        ]

        for tid in ready:
            u = units_map[tid]
            if u <= available:
                start = time
                end = time + durations[tid]
                result[tid] = (start, end)
                started.add(tid)
                available -= u
                running.append((end, tid, u))

        if len(completed) == len(durations):
            break

        if not running:
            raise ValueError("cycle dependency")

        time = min(end for end, _, _ in running)

    jobs = [
        {"id": tid, "start": result[tid][0], "end": result[tid][1]}
        for tid in sorted(result)
    ]
    makespan = max((end for _, end in result.values()), default=0)
    return {"jobs": jobs, "makespan": makespan}
```