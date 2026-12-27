"""AR47 diagnosis: does accumulated knowledge make later problems solvable and cheaper? (reads runs only)
Compares each frozen engine with itself without accumulated knowledge (MOFF arms) on the AR46 independent sets."""
import json, collections
D = "results/L3/ar47/diag"; R46 = "results/L3/ar46/runs"
P = {"A46n": R46, "C29R": R46, "A46nMOFF": D, "C29RMOFF": D}
rows = lambda s, a: {e["name"]: e for e in json.load(open(f"{P[a]}/{s}_{a}.json"))}


def how(e):
    sp = json.dumps(e.get("spec") or {})
    if e["verdict"] != "VERIFIED":
        return None
    return "knowledge" if ('"lib:' in sp or '"rev:' in sp) else "fresh"


out = {}
for eng in ("A46n", "C29R"):
    by = collections.defaultdict(collections.Counter)
    for s in ("S11", "S12B"):
        m, z = rows(s, eng), rows(s, eng + "MOFF")
        for n in m:
            g = m[n]["generation"]; b = by[g]
            b["n"] += 1
            b["V_mem"] += m[n]["verdict"] == "VERIFIED"; b["V_nomem"] += z[n]["verdict"] == "VERIFIED"
            b["W_mem"] += m[n]["verdict"] == "WRONG"; b["W_nomem"] += z[n]["verdict"] == "WRONG"
            b["only_mem"] += m[n]["verdict"] == "VERIFIED" and z[n]["verdict"] != "VERIFIED"
            b["only_nomem"] += z[n]["verdict"] == "VERIFIED" and m[n]["verdict"] != "VERIFIED"
            b["cpu_mem"] += m[n]["worker_task_cpu"] or 0; b["cpu_nomem"] += z[n]["worker_task_cpu"] or 0
            b["q_mem"] += m[n]["queries"]; b["q_nomem"] += z[n]["queries"]
            b["by_knowledge"] += how(m[n]) == "knowledge"
            if m[n]["verdict"] == "VERIFIED" and z[n]["verdict"] == "VERIFIED":
                b["both"] += 1; b["cpu_both_mem"] += m[n]["worker_task_cpu"] or 0; b["cpu_both_nomem"] += z[n]["worker_task_cpu"] or 0
    tot = collections.Counter()
    for g in by:
        tot.update(by[g])
    out[eng] = {"by_generation": {g: {k: round(v, 2) for k, v in by[g].items()} for g in sorted(by)},
                "total": {k: round(v, 2) for k, v in tot.items()}}
json.dump(out, open(f"{D}/growth.json", "w"), indent=1)
for eng in out:
    t = out[eng]["total"]
    print(eng, "V mem/nomem", t["V_mem"], t["V_nomem"], "only_mem", t["only_mem"], "only_nomem", t["only_nomem"], "W", t["W_mem"], t["W_nomem"],
          "cpu", t["cpu_mem"], t["cpu_nomem"], "q", t["q_mem"], t["q_nomem"], "both-solved cpu", t["cpu_both_mem"], t["cpu_both_nomem"], "n_both", t["both"])
    for g, b in out[eng]["by_generation"].items():
        print("   g", g, {k: b.get(k) for k in ("n", "V_mem", "V_nomem", "only_mem", "only_nomem", "cpu_mem", "cpu_nomem", "cpu_both_mem", "cpu_both_nomem", "by_knowledge")})
