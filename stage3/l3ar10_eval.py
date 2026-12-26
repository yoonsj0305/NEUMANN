"""AR10 C adoption gates (contract results/L3/L3_AR10_CONTRACT.md, amendment 1). Usage: python3 l3ar10_eval.py"""
import json, os, subprocess
from collections import Counter, defaultdict

P = "results/L3/ar10/runsP"; R = "results/L3/ar10/runs"; D = "results/L3/ar10/dev196"
SETS = ("eval1", "probe", "attention", "memory", "E1", "E2", "R1", "R2")
PUB, DEV, NEW = SETS[:4], ("E1", "E2"), ("R1", "R2")


def rows(path):
    return json.load(open(path)) if os.path.exists(path) else []


def by(d, arm, sets=SETS):
    return {(s, r["name"]): r for s in sets for r in rows(f"{d}/{s}_{arm}.json")}


def main():
    out = {}
    # 174 tasks, two paired repetitions
    rep = {}
    for k in ("rep1", "rep2"):
        B, C = by(f"{P}/{k}", "BASE10"), by(f"{P}/{k}", "C10")
        ch = [[*key, B[key]["verdict"], C[key]["verdict"], (C[key].get("spec") or {}).get("form")] for key in B if key in C and B[key]["verdict"] != C[key]["verdict"]]
        lc = [key for key in C if (C[key].get("spec") or {}).get("form") == "LC"]
        irr = [key for key in C if key in B and key not in lc]
        cb = sum(B[key]["process_cpu"] for key in irr); cc = sum(C[key]["process_cpu"] for key in irr)
        rep[k] = {"n": len(C), "changes": ch, "lc_answers": [list(k_) for k_ in lc], "cpu_irrelevant_base": round(cb, 1),
                  "cpu_irrelevant_c10": round(cc, 1), "ratio_irrelevant": round(cc / cb, 3),
                  "cpu_all_base": round(sum(r["process_cpu"] for r in B.values()), 1), "cpu_all_c10": round(sum(r["process_cpu"] for r in C.values()), 1),
                  "queries_base": sum(r["queries"] for r in B.values()), "queries_c10": sum(r["queries"] for r in C.values())}
    out["paired_174"] = rep
    au = subprocess.run(["python3", "l3ar7_audit.py", f"{P}/rep*/*_C10.json"], capture_output=True, text=True).stdout.strip()
    au2 = subprocess.run(["python3", "l3ar7_audit.py", f"{R}/*_C10.json"], capture_output=True, text=True).stdout.strip()
    out["evidence_audit_174"], out["evidence_audit_lineages"] = au.splitlines()[:3], au2.splitlines()[:3]
    # lineage sets
    lin = {}
    for f in ("TC", "S1"):
        lin[f] = {}
        for a in ("BASE10", "C10", "M10", "STDINCG", "C10MEMOFF"):
            Rr = rows(f"{R}/{f}_{a}.json")
            if not Rr:
                continue
            g = defaultdict(Counter); cpu = defaultdict(float); q = defaultdict(int)
            for r in Rr:
                g[r["generation"]][r["verdict"]] += 1; cpu[r["generation"]] += r["process_cpu"]; q[r["generation"]] += r["queries"]
            lin[f][a] = {"by_generation": {k: {"V": g[k]["VERIFIED"], "W": g[k]["WRONG"], "n": sum(g[k].values()),
                                               "cpu": round(cpu[k], 2), "cpu_per_task": round(cpu[k] / max(1, sum(g[k].values())), 3),
                                               "queries": q[k]} for k in sorted(g)},
                         "V": sum(c["VERIFIED"] for c in g.values()), "W": sum(c["WRONG"] for c in g.values()),
                         "cpu_total": round(sum(cpu.values()), 2),
                         "lc_answers": sum(1 for r in Rr if (r.get("spec") or {}).get("form") == "LC")}
    out["lineages"] = lin
    # revision (G3 of AR8): C10 from rep1 for E1 E2 R1 R2, NOREV / MEMOFF from runs
    revs, causal, unjust = [], [], []
    for s in DEV + NEW:
        X = by(f"{P}/rep1", "C10", (s,)); N = by(R, "C10NOREV", (s,))
        for key, r in X.items():
            if r.get("revision"):
                revs.append([s, key[1], r["revision"]["kind"], r["meta"].get("type"), r["verdict"]])
                if r["meta"].get("type") in ("correct", "unneeded"):
                    unjust.append(key[1])
            uses = '"rev:' in json.dumps(r.get("spec"), default=str) or ".rev" in json.dumps(r.get("spec"), default=str)
            if r["verdict"] == "VERIFIED" and (uses or r.get("revision")) and N.get(key, {}).get("verdict") != "VERIFIED":
                causal.append([s, key[1], r["generation"]])
    out["revision"] = {"revisions": revs, "causal": causal, "later_generation": [c for c in causal if c[2] == 3], "unjust": unjust}
    if os.path.exists(f"{D}/judged_C10.json"):
        out["dev196"] = {k: v for k, v in json.load(open(f"{D}/judged_C10.json")).items() if k != "new_verified"}
    json.dump(out, open("results/L3/ar10/summary.json", "w"), indent=1, default=str)
    return out


if __name__ == "__main__":
    print(json.dumps(main(), indent=1, default=str)[:6000])
