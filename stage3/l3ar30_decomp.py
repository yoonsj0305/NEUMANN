"""AR30 cost decomposition (unprofiled timers). Per task: solve = exact + search + vals + verify(rest of solve);
constants invention (inside search or verification); construction (l3struct, FACT); gate; rest of the task.
Usage: python3 l3ar30_decomp.py <runs_dir> <arm>"""
import json, glob, os, sys, collections
R, A = sys.argv[1], sys.argv[2]
agg = collections.defaultdict(collections.Counter)
for f in glob.glob(f"{R}/*_{A}.json"):
    for e in json.load(open(f)):
        if e["domain"] not in ("rel", "nat", "list"):
            continue
        ev = e.get("evidence") or {}
        task = e["worker_task_cpu"] or 0
        solve = ev.get("cpu_solve") or 0
        ex, se, va = ev.get("cpu_exact") or 0, ev.get("cpu_search") or 0, ev.get("cpu_vals") or 0
        st = sum((c.get("cpu") or 0) for c in e.get("struct_calls") or [])
        fa = (e.get("fact") or {}).get("cpu") or 0
        ga = (e.get("gate") or {}).get("cpu") or 0
        form = (e.get("spec") or {}).get("form")
        cls = "construct" if form in ("FACT", "STRUCT") else ("exact" if form in ("L2", "C1", "LC") else "search/other")
        for g in (("ALL", e["verdict"]), (e["domain"], e["verdict"]), ("ALL", e["verdict"], cls)):
            c = agg[g]
            c["n"] += 1; c["task"] += task; c["solve"] += solve; c["exact"] += ex; c["search"] += se; c["vals"] += va
            c["verify"] += max(0, solve - ex - se - va); c["struct"] += st; c["fact"] += fa; c["gate"] += ga
            c["rest"] += max(0, task - solve - st - fa - ga)
out = {"|".join(k): {a: round(b, 1) for a, b in v.items()} for k, v in sorted(agg.items(), key=str)}
json.dump(out, open(os.path.join(R, "..", f"decomp_{A}.json"), "w"), indent=1)
for k, v in out.items():
    print(k, v)
