"""AR22 evaluation: C22 vs C16 (AR21 run) preservation; C22 vs C21P paired (correct, wrong, PARTIAL, CPU, search skipped)."""
import json, os, collections
R21, R22 = "results/L3/ar21/runs", "results/L3/ar22/runs"
SETS = ["eval1", "probe", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3"]


def load(d, s, a):
    p = f"{d}/{s}_{a}.json"
    return {(e["name"], e["generation"]): e for e in json.load(open(p))} if os.path.exists(p) else None


out = {}
pres = collections.Counter(); changes = []
for s in SETS:
    a, b = load(R21, s, "C16"), load(R22, s, "C22")
    for k in a:
        x, y = a[k], b[k]
        pres["n"] += 1
        if x["verdict"] != y["verdict"]:
            changes.append([s, k[0], k[1], x["verdict"], y["verdict"], (y.get("spec") or {}).get("form")])
            pres["lost_cert"] += x["verdict"] == "VERIFIED" and y["verdict"] != "VERIFIED"
            pres["extra_wrong"] += y["verdict"] == "WRONG" and x["verdict"] != "WRONG"
out["preservation_C22_vs_C16"] = {"counts": dict(pres), "changes": changes}
for group, sets in (("12sets", SETS), ("X21+X22", ["X21", "X22"])):
    g = {}
    for arm in ("C21P", "C22"):
        c = collections.Counter(); bydom = collections.defaultdict(collections.Counter)
        for s in sets:
            for e in (load(R22, s, arm) or {}).values():
                c["n"] += 1; c[e["verdict"]] += 1; c["cpu"] += e["worker_task_cpu"] or 0
                c["search_skipped"] += bool(e.get("search_skipped"))
                c["struct_accepted"] += bool((e.get("struct") or {}).get("accepted"))
                c["queries"] += e["queries"]
                bydom[e["domain"]]["cpu"] += e["worker_task_cpu"] or 0; bydom[e["domain"]]["skipped"] += bool(e.get("search_skipped"))
                bydom[e["domain"]]["VERIFIED"] += e["verdict"] == "VERIFIED"
        c["cpu"] = round(c["cpu"], 1)
        g[arm] = dict(c); g[arm]["by_domain"] = {d: {k: round(v, 1) for k, v in x.items()} for d, x in bydom.items()}
    out[group] = g
# X21/X22 by kind for C22
kinds = collections.defaultdict(collections.Counter)
for s in ("X21", "X22"):
    for arm in ("C21P", "C22"):
        for e in (load(R22, s, arm) or {}).values():
            kinds[(s, arm, e["name"].split("-", 2)[2])][e["verdict"]] += 1
out["X_by_kind"] = {f"{s}/{a}/{k}": dict(v) for (s, a, k), v in sorted(kinds.items())}
# AR21 references (unpaired)
ref = {}
for s in SETS:
    for arm in ("C16", "C21FB"):
        for e in (load(R21, s, arm) or {}).values():
            ref.setdefault(arm, collections.Counter())["cpu"] += e["worker_task_cpu"] or 0
out["AR21_reference_cpu_12sets"] = {a: round(v["cpu"], 1) for a, v in ref.items()}
json.dump(out, open("results/L3/ar22/summary.json", "w"), indent=1, default=str)
print(json.dumps({k: v for k, v in out.items() if k != "X_by_kind"}, indent=1, default=str)[:5000])
for k, v in out["X_by_kind"].items():
    print(k, v)
