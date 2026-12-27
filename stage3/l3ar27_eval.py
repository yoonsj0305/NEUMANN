"""AR27 evaluation (contract results/L3/L3_AR27_CONTRACT.md)."""
import json, os, collections
R21, R = "results/L3/ar21/runs", "results/L3/ar27/runs"
SETS = ["eval1", "probe", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3"]
ALL = SETS + ["X21", "X22", "R24", "L26"]
load = lambda d, s, a: {(e["name"], e["generation"]): e for e in json.load(open(f"{d}/{s}_{a}.json"))}
out = {}
for arm in ("C26F", "C27A"):
    loss, neww, gain = [], [], []
    for s in SETS:
        a, b = load(R21, s, "C16"), load(R, s, arm)
        for k in a:
            va, vb = a[k]["verdict"], b[k]["verdict"]
            if va == "VERIFIED" and vb != "VERIFIED": loss.append([s, k[0], vb])
            if va != "VERIFIED" and vb == "VERIFIED": gain.append([s, k[0], va])
            if vb == "WRONG" and va != "WRONG": neww.append([s, k[0], va])
    out[arm] = {"loss": loss, "gain": gain, "new_wrong": neww,
                "verdicts": {s: dict(collections.Counter(e["verdict"] for e in load(R, s, arm).values())) for s in ["X21", "X22", "R24", "L26", "probe"]},
                "cpu": {s: round(sum(e["worker_task_cpu"] or 0 for e in load(R, s, arm).values()), 1) for s in ALL},
                "cpu_exact": round(sum((e.get("evidence") or {}).get("cpu_exact") or 0 for s in ALL for e in load(R, s, arm).values()), 1),
                "lib_in_mean": round(sum(e["library_in"] or 0 for s in ALL for e in load(R, s, arm).values()) / sum(len(load(R, s, arm)) for s in ALL), 2)}
    out[arm]["cpu_total"] = round(sum(out[arm]["cpu"].values()), 1)
diff = []
for s in ALL:
    a, b = load(R, s, "C26F"), load(R, s, "C27A")
    diff += [[s, k[0], a[k]["verdict"], b[k]["verdict"]] for k in a if a[k]["verdict"] != b[k]["verdict"]]
out["verdict_diff_C26F_C27A"] = diff
out["ratio"] = round(out["C27A"]["cpu_total"] / out["C26F"]["cpu_total"], 3)
json.dump(out, open("results/L3/ar27/summary.json", "w"), indent=1)
for k, v in out.items(): print(k, v)
