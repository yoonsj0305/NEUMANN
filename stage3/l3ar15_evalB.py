"""AR15 P0-B evaluation: paired Z15 | W15 (same deployment ar15a, same time window). Verdict changes, certified loss,
extra wrong, C2 level CPU (incl. witness acquisition), total worker CPU, deterministic work (skipped candidates).
Usage: python3 l3ar15_evalB.py"""
import json, glob, os, collections
D = "results/L3/ar15/B/runs"
SETS = ["eval1", "probe", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2"]


def load(s, a):
    return {(e["name"], e["generation"]): e for e in json.load(open(f"{D}/{s}_{a}.json"))}


out = {"sets": {}, "changes": []}
tot = collections.Counter()
for s in SETS:
    z, w = load(s, "Z15"), load(s, "W15")
    c = collections.Counter()
    for k in z:
        a, b = z[k], w.get(k)
        if b is None:
            c["missing"] += 1; continue
        c["n"] += 1
        c["cpu_Z"] += a["worker_task_cpu"] or 0; c["cpu_W"] += b["worker_task_cpu"] or 0
        for arm, e in (("Z", a), ("W", b)):
            bf = ((e.get("levels") or {}).get("by_family") or {})
            c["c2cpu_" + arm] += bf.get("C2", [0, 0])[1]
            cg = e.get("cegis") or {}
            c["witness_cpu_" + arm] += cg.get("c2_witness_cpu", 0) or 0
        cg = b.get("cegis") or {}
        c["c2_calls_W"] += "c2_witness" in cg
        c["c2_witness_W"] += bool(cg.get("c2_witness"))
        c["skipped_W"] += cg.get("c2_skipped", 0) or 0
        if a["verdict"] != b["verdict"]:
            out["changes"].append([s, k[0], k[1], a["verdict"], b["verdict"]])
            c["lost_cert"] += a["verdict"] == "VERIFIED" and b["verdict"] != "VERIFIED"
            c["extra_wrong"] += b["verdict"] == "WRONG" and a["verdict"] != "WRONG"
        if a.get("spec") != b.get("spec"):
            c["spec_diff"] += 1
    out["sets"][s] = {k: round(v, 3) if isinstance(v, float) else v for k, v in c.items()}
    tot.update(c)
out["total"] = {k: round(v, 3) if isinstance(v, float) else v for k, v in tot.items()}
t = out["total"]
out["ratios"] = {"total_cpu_W/Z": round(t["cpu_W"] / t["cpu_Z"], 4),
                 "c2_cpu_incl_witness_W/Z": round((t["c2cpu_W"] + t.get("witness_cpu_W", 0)) / max(t["c2cpu_Z"], 1e-9), 4)}
json.dump(out, open("results/L3/ar15/B/summary.json", "w"), indent=1)
print(json.dumps({"total": out["total"], "ratios": out["ratios"], "changes": out["changes"]}, indent=1))
