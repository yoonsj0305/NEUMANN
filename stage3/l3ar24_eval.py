"""AR24 evaluation (contract results/L3/L3_AR24_CONTRACT.md)."""
import json, os, collections, sys
ARM = sys.argv[1] if len(sys.argv) > 1 else "C24"
R21, R23, R = "results/L3/ar21/runs", "results/L3/ar23/runs", (sys.argv[2] if len(sys.argv) > 2 else "results/L3/ar24/runs")
R24A = "results/L3/ar24/runs"
SETS = ["eval1", "probe", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3"]


def load(d, s, a):
    p = f"{d}/{s}_{a}.json"
    return {(e["name"], e["generation"]): e for e in json.load(open(p))} if os.path.exists(p) else None


def tot(rows):
    c = collections.Counter()
    for e in rows:
        c["n"] += 1; c[e["verdict"]] += 1; c["cpu"] += e["worker_task_cpu"] or 0; c["queries"] += e["queries"]
        c["search_cpu"] += e.get("search_cpu") or 0; c["search_skipped"] += bool(e.get("search_skipped"))
        cc = e.get("common_check")
        if cc:
            c["common_checks"] += 1; c["common_rejected"] += cc["rejected"]; c["common_with_construct_points"] += cc["construct_points"] > 0
    return {k: round(v, 2) if isinstance(v, float) else v for k, v in c.items()}


out = {}
# P0 (1): R24
r22, r24 = load(R24A, "R24", "C22"), load(R, "R24", ARM)
tab = []
for k in r24:
    a, b = r22[k], r24[k]
    sizes = sorted({x[0] for x in []})
    tab.append({"task": k[0], "type": b["meta"]["kind"], "C22": a["verdict"], "C22_form": (a["spec"] or {}).get("form"),
                "C24": b["verdict"], "C24_form": (b["spec"] or {}).get("form"), "C24_fact": (b.get("fact") or {}).get("why"),
                "C24_queries": b["queries"], "C24_cpu": b["worker_task_cpu"], "C22_cpu": a["worker_task_cpu"],
                "C24_search_cpu": b.get("search_cpu"), "C22_search_cpu": a.get("search_cpu"), "checked": b["checked"]})
out["R24"] = tab
for t in "ABC":
    for arm, rr in (("C22", r22), (ARM, r24)):
        c = collections.Counter(e["verdict"] for e in rr.values() if e["meta"]["kind"] == t)
        out[f"R24_{t}_{arm}"] = dict(c)
out["R24_tot_C22"], out["R24_tot_" + ARM] = tot(r22.values()), tot(r24.values())
# P0 (2,3): preservation, X, search skipping
loss, gain, neww = [], [], []
for s in SETS:
    a, b = load(R21, s, "C16"), load(R, s, ARM)
    if b is None:
        continue
    for k in a:
        va, vb = a[k]["verdict"], b[k]["verdict"]
        if va == "VERIFIED" and vb != "VERIFIED":
            loss.append([s, k[0], va, vb])
        elif va != "VERIFIED" and vb == "VERIFIED":
            gain.append([s, k[0], va, vb])
        if vb == "WRONG" and va != "WRONG":
            neww.append([s, k[0], va, vb])
out["preservation"] = {"loss": loss, "gain": gain, "new_wrong": neww}
for grp, sets in (("12sets", SETS), ("X", ["X21", "X22"])):
    for arm, d in (("C22", R23), (ARM, R)):
        rows = [e for s in sets for e in (load(d, s, arm) or {}).values()]
        out[f"{grp}_{arm}"] = tot(rows)
xc = []
for s in ("X21", "X22"):
    a, b = load(R23, s, "C22"), load(R, s, ARM)
    for k in b:
        if a[k]["verdict"] != b[k]["verdict"]:
            xc.append([k[0], a[k]["verdict"], b[k]["verdict"], (b[k]["spec"] or {}).get("form"), (b[k].get("fact") or {}).get("why")])
out["X_changes_C22_to_C24"] = xc
json.dump(out, open(os.path.join(R, "..", f"summary_{ARM}.json"), "w"), indent=1, default=str)
for k, v in out.items():
    if k != "R24":
        print(k, v)
for t in tab:
    print(t)
