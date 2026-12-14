"""AR11 evaluation (contract results/L3/L3_AR11_CONTRACT.md). Usage: python3 l3ar11_eval.py"""
import json, os, subprocess
from collections import Counter, defaultdict

R = "results/L3/ar11/runs"; P = "results/L3/ar11/runsP"; D = "results/L3/ar11/dev196"
SETS = ("eval1", "probe", "attention", "memory", "E1", "E2", "R1", "R2")


def rows(p):
    return json.load(open(p)) if os.path.exists(p) else []


def gen_table(rs):
    g = defaultdict(list)
    for r in rs:
        g[r["generation"]].append(r)
    out = {}
    for k in sorted(g):
        x = g[k]
        out[k] = {"n": len(x), "V": sum(r["verdict"] == "VERIFIED" for r in x), "W": sum(r["verdict"] == "WRONG" for r in x),
                  "worker_cpu_per_task": round(sum(r.get("worker_task_cpu") or 0 for r in x) / len(x), 3),
                  "process_cpu_per_task": round(sum(r["process_cpu"] for r in x) / len(x), 3),
                  "queries": sum(r["queries"] for r in x),
                  "lc_first": sum(1 for r in x if (r.get("evidence") or {}).get("lc_first")),
                  "lc_answers": sum(1 for r in x if (r.get("spec") or {}).get("form") == "LC")}
    return out


def main():
    out = {"towers": {}, "pairs": {}}
    for f in ("S2", "S1"):
        out["towers"][f] = {a: gen_table(rows(f"{R}/{f}_{a}.json")) for a in ("C11", "B11", "F11") if rows(f"{R}/{f}_{a}.json")}
        C = {r["name"]: r for r in rows(f"{R}/{f}_C11.json")}
        for a in ("B11", "F11"):
            X = {r["name"]: r for r in rows(f"{R}/{f}_{a}.json")}
            if not X:
                continue
            ch = [[n, C[n]["verdict"], X[n]["verdict"], (C[n].get("spec") or {}).get("form"), (X[n].get("spec") or {}).get("form")]
                  for n in X if n in C and C[n]["verdict"] != X[n]["verdict"]]
            same_law = sum(1 for n in X if n in C and json.dumps(C[n].get("spec"), sort_keys=True, default=str) ==
                           json.dumps(X[n].get("spec"), sort_keys=True, default=str))
            out["pairs"][f"{f}:{a}_vs_C11"] = {"verdict_changes": ch, "same_law": same_law, "n": len(X)}
    reg = {}
    for k, arms in (("rep1", ("C11", "B11", "F11")), ("rep2", ("C11", "B11"))):
        A = {a: {(s, r["name"]): r for s in SETS for r in rows(f"{P}/{k}/{s}_{a}.json")} for a in arms}
        base = A["C11"]
        reg[k] = {}
        for a in arms:
            X = A[a]
            reg[k][a] = {"n": len(X), "cpu": round(sum(r["process_cpu"] for r in X.values()), 1),
                         "worker_cpu": round(sum(r.get("worker_task_cpu") or 0 for r in X.values()), 1),
                         "queries": sum(r["queries"] for r in X.values()),
                         "changes_vs_C11": [[*key, base[key]["verdict"], X[key]["verdict"]] for key in X if key in base and base[key]["verdict"] != X[key]["verdict"]],
                         "lc_first_tasks": sum(1 for r in X.values() if (r.get("evidence") or {}).get("lc_first"))}
            if a != "C11" and reg[k]["C11"]["cpu"]:
                reg[k][a]["cpu_ratio_vs_C11"] = round(reg[k][a]["cpu"] / reg[k]["C11"]["cpu"], 3)
    out["regression_174"] = reg
    s3 = {}
    for a in ("C11", "RIP0"):
        for r in rows(f"{R}/S3_{a}.json"):
            s3.setdefault(a, {})[r["name"]] = {"verdict": r["verdict"], "form": (r.get("spec") or {}).get("form"),
                                                 "revision": (r.get("revision") or {}).get("kind") if r.get("revision") else None,
                                                 "ingest": r.get("ingest")}
    out["S3"] = s3
    au = subprocess.run(["python3", "l3ar7_audit.py", f"{R}/*_B11.json"], capture_output=True, text=True).stdout.strip()
    au2 = subprocess.run(["python3", "l3ar7_audit.py", f"{P}/rep*/*_B11.json"], capture_output=True, text=True).stdout.strip()
    out["evidence_audit"] = {"towers_B11": au.splitlines()[:1], "174_B11": au2.splitlines()[:1]}
    if os.path.exists(f"{D}/judged_B11.json"):
        out["dev196_B11"] = {k: v for k, v in json.load(open(f"{D}/judged_B11.json")).items() if k != "new_verified"}
    json.dump(out, open("results/L3/ar11/summary.json", "w"), indent=1, default=str)
    return out


if __name__ == "__main__":
    main()
    print(open("results/L3/ar11/summary.json").read()[:5000])
