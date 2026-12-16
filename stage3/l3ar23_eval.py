import json, os, collections
R21, R = "results/L3/ar21/runs", "results/L3/ar23/runs"
SETS = ["eval1", "probe", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3"]
def load(d, s, a):
    p = f"{d}/{s}_{a}.json"
    return {(e["name"], e["generation"]): e for e in json.load(open(p))} if os.path.exists(p) else None
out = {}
for arm in ("C22", "C23"):
    ch = []
    for s in SETS:
        a, b = load(R21, s, "C16"), load(R, s, arm)
        for k in a:
            if a[k]["verdict"] != b[k]["verdict"]:
                ch.append([s, k[0], a[k]["verdict"], b[k]["verdict"]])
    out[f"preservation_{arm}"] = ch
for group, sets in (("12sets", SETS), ("X", ["X21", "X22"])):
    for arm in ("C22", "C23"):
        c = collections.Counter(); dom = collections.defaultdict(collections.Counter)
        for s in sets:
            for e in load(R, s, arm).values():
                c["n"] += 1; c[e["verdict"]] += 1; c["cpu"] += e["worker_task_cpu"] or 0; c["queries"] += e["queries"]
                c["struct_attempts"] += len(e.get("struct_calls") or []); c["search_skipped"] += bool(e.get("search_skipped"))
                d = dom[e["domain"]]; d["cpu"] += e["worker_task_cpu"] or 0; d["attempts"] += len(e.get("struct_calls") or [])
                for g, a in (e.get("applicability") or {}).items():
                    c[f"app:{a['status']}"] += 1
        c["cpu"] = round(c["cpu"], 1)
        out[f"{group}_{arm}"] = dict(c); out[f"{group}_{arm}_by_domain"] = {k: {x: round(y, 1) for x, y in v.items()} for k, v in dom.items()}
json.dump(out, open("results/L3/ar23/B_summary.json", "w"), indent=1)
for k, v in out.items(): print(k, v)
