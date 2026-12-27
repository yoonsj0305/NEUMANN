"""EVAL1 prep gates C1, C3, C4 (C2 in l3e1_conformance.py)."""
import json
from collections import Counter
import l3s15_judge as J
R = "results/L3/eval1prep/runs"
out = {}
same = tot = 0
for d in ("nat", "list", "rel"):
    a = json.load(open(f"{R}/DAU_{d}.json"))["results"]; b = json.load(open(f"results/L3/sr16/runs/DAU_{d}.json"))["results"]
    for k in b:
        tot += 1; same += json.dumps(a[k]["spec"], sort_keys=True) == json.dumps(b[k]["spec"], sort_keys=True)
out["C1"] = {"identical": same, "of": tot}
for cfg in ("f16q16", "f8q64"):
    viol = defect = 0; cpu = []; st = Counter(); o = Counter(); q = 0; denied = 0
    for d in ("nat", "list", "rel"):
        f = json.load(open(f"{R}/DAFU_{cfg}_{d}.json"))
        for m in f["session"].values():
            viol += m.get("query_cap_violations") or 0; defect += bool(m.get("worker_defect"))
        for k, r in f["results"].items():
            fam, seed = k.split("|")
            cpu.append(r["cpu"]); st[r.get("status")] += 1; q += r.get("queries", 0); denied += r.get("queries_denied_by_cap", 0) or 0
            o[J.judge(d, fam, seed, r["spec"])] += 1
    out[cfg] = {"C3_cap_violations": viol, "C3_worker_defects": defect, "C4_max_task_cpu": max(cpu), "C4_over_25": sum(c > 25 for c in cpu),
                "statuses": {str(k): v for k, v in st.items()}, "outcomes_dev_only": dict(o), "queries": q, "denied_by_cap": denied}
c2 = json.load(open("results/L3/eval1prep/c2.json"))
out["C2"] = {"rc": c2["rc"], "defect": c2["defect"], "statuses": {k: v["status"] for k, v in c2["records"].items()}}
json.dump(out, open("results/L3/eval1prep/summary.json", "w"), indent=1)
print(json.dumps(out, indent=1))
