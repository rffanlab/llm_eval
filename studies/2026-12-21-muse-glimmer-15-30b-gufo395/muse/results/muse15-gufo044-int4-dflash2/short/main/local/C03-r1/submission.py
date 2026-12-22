def schedule(tasks, capacity):
    if not tasks:
        return {"jobs": [], "makespan": 0}
    if not isinstance(capacity, int) or isinstance(capacity, bool) or capacity <= 0:
        raise ValueError("capacity must be a positive integer")
    info = {}
    for task in tasks:
        if not isinstance(task, dict):
            raise ValueError("task must be a dict")
        try:
            tid = task["id"]
            duration = task["duration"]
            units = task["units"]
            deps = task["deps"]
        except KeyError:
            raise ValueError("task missing required field")
        if not isinstance(tid, str):
            raise ValueError("id must be a string")
        if tid in info:
            raise ValueError("duplicate id")
        if not isinstance(duration, int) or isinstance(duration, bool) or duration <= 0:
            raise ValueError("duration must be a positive integer")
        if not isinstance(units, int) or isinstance(units, bool) or units <= 0:
            raise ValueError("units must be a positive integer")
        if units > capacity:
            raise ValueError("units exceeds capacity")
        if not isinstance(deps, (list, tuple)):
            raise ValueError("deps must be a list")
        deps_copy = list(deps)
        for d in deps_copy:
            if not isinstance(d, str):
                raise ValueError("dependency must be a string")
        info[tid] = (duration, units, deps_copy)
    for tid, (_, _, deps) in info.items():
        for d in deps:
            if d not in info:
                raise ValueError("unknown dependency")
    dependents = {tid: [] for tid in info}
    indeg = {}
    for tid, (_, _, deps) in info.items():
        uniq = set(deps)
        indeg[tid] = len(uniq)
        for d in uniq:
            dependents[d].append(tid)
    queue = [tid for tid, deg in indeg.items() if deg == 0]
    seen = 0
    while queue:
        cur = queue.pop()
        seen += 1
        for nxt in dependents[cur]:
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                queue.append(nxt)
    if seen != len(info):
        raise ValueError("cycle dependency")
    sorted_ids = sorted(info.keys())
    started = set()
    completed = set()
    running = []
    jobs_map = {}
    t = 0
    used = 0
    while len(completed) < len(info):
        if running:
            still = []
            for end, tid, u in running:
                if end <= t:
                    completed.add(tid)
                    used -= u
                else:
                    still.append((end, tid, u))
            running = still
        for tid in sorted_ids:
            if tid in started:
                continue
            duration, units, deps = info[tid]
            ready = True
            for d in deps:
                if d not in completed:
                    ready = False
                    break
            if not ready:
                continue
            if used + units <= capacity:
                started.add(tid)
                end = t + duration
                jobs_map[tid] = (t, end)
                running.append((end, tid, units))
                used += units
        if not running:
            raise ValueError("cycle dependency")
        t = min(end for end, _, _ in running)
    jobs = [{"id": tid, "start": jobs_map[tid][0], "end": jobs_map[tid][1]} for tid in sorted_ids]
    makespan = max((end for _, end in jobs_map.values()), default=0)
    return {"jobs": jobs, "makespan": makespan}