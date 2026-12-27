"""AR9 track A gates (contract results/L3/L3_AR9_CONTRACT.md). Candidate A9 (= I9), same-run references BASE8 (I5 options),
BASE9 (I8 options) and STD-INC. Usage: python3 l3ar9_eval.py"""
import json, os
from collections import Counter

B, C, A = "results/L3/ar9/A/runsF", "results/L3/ar9/A/runsF", "results/L3/ar9/A/runsF"
PUB, DEV, NEW = ("eval1", "probe", "attention", "memory"), ("E1", "E2"), ("R1", "R2")
CAND, NOREV, MEMOFF = "A9", "A9NOREV", "A9MEMOFF"


def rows(path):
    return json.load(open(path)) if os.path.exists(path) else None


def V(path):
    R = rows(path)
    return {r["name"]: r for r in R} if R else {}


def main():
    out = {"candidate": CAND}
    lost, xw, union_n = [], [], 0
    for s in PUB + DEV:
        if s in PUB:
            srcs = [f"results/L3/ar1/runs/{s}_FULL.json", f"results/L3/ar1/runs/{s}_FROZEN.json"]
        else:
            srcs = [f"results/L3/ar2/runs/{s}_AR1.json", f"results/L3/ar2/runs/{s}_FROZEN.json"]
        srcs += [f"results/L3/ar3/runsG/{s}_DR4G.json", f"results/L3/ar4/runsA/{s}_STDINCG.json", f"results/L3/ar4/runsB/{s}_SSR3.json", f"results/L3/ar5/runs/{s}_SS6.json"]
        U = set()
        for p in srcs:
            U |= {n for n, r in V(p).items() if r["verdict"] == "VERIFIED"}
        union_n += len(U)
        Z = V(srcs[1])
        X = V(f"{B}/{s}_{CAND}.json")
        lost += [f"{s}:{n}:{X[n]['verdict']}" for n in sorted(U) if X[n]["verdict"] != "VERIFIED"]
        xw += [f"{s}:{n}" for n in X if X[n]["verdict"] == "WRONG" and Z[n]["verdict"] != "WRONG"]
    d = json.load(open("results/L3/ar9/A/dev196/judged_A9.json"))
    out["G1"] = {"union_certified": union_n, "lost": lost, "extra_wrong_vs_frozen": xw,
                 "dev196": {k: d[k] for k in ("n", "outcomes", "base", "base_kept", "wrong", "budget_hits", "max_cpu", "total_cpu")},
                 "yes": not lost and not xw and d["base_kept"] == 184 and not d["wrong"]}
    over, defects, rss, stops, cpus = 0, 0, 0.0, 0, []
    for s in PUB + DEV:
        for r in rows(f"{B}/{s}_{CAND}.json"):
            over += bool((r.get("rusage") or {}).get("signal") or r["process_cpu"] > 25)
            defects += r["verdict"] == "DEFECT"; rss = max(rss, (r.get("rusage") or {}).get("maxrss_mb") or 0)
            stops += bool(r.get("cpu_budget_hit")); cpus.append(r["process_cpu"])
    for s in NEW:
        for r in rows(f"{C}/{s}_{CAND}.json"):
            over += bool((r.get("rusage") or {}).get("signal") or r["process_cpu"] > 25)
            defects += r["verdict"] == "DEFECT"; rss = max(rss, (r.get("rusage") or {}).get("maxrss_mb") or 0)
            stops += bool(r.get("cpu_budget_hit")); cpus.append(r["process_cpu"])
    out["G2"] = {"overrun": over, "defects": defects, "max_rss_mb": rss, "budget_stops": stops + d["budget_hits"],
                 "max_task_cpu": max(cpus + [d["max_cpu"]]), "yes": over == 0 and defects == 0 and rss <= 2048 and d["budget_hits"] == 0}
    viol = []
    for s in PUB + DEV:
        R = rows(f"{B}/{s}_{CAND}.json")
        for g in sorted({r["generation"] for r in R}):
            prev = [r for r in R if r["generation"] == g - 1]
            for r in [r for r in R if r["generation"] == g]:
                exp = sum(p["library_out"] for p in prev if p["domain"] == r["domain"]) if g > 1 else 0
                if r["library_in"] != exp:
                    viol.append([s, r["name"], r["library_in"], exp])
    for s in NEW:
        R = rows(f"{C}/{s}_{CAND}.json")
        for g in (2, 3):
            exp = sum(p["library_out"] for p in R if p["generation"] == g - 1)
            viol += [[s, r["name"], r["library_in"], exp] for r in R if r["generation"] == g and r["library_in"] != exp]
    out["G3"] = {"violations": viol, "yes": not viol}
    g4 = {"revisions": [], "causal": [], "unjust": []}
    for s, (cand, norev, memoff) in [(s, (f"{C}/{s}_{CAND}.json", f"{C}/{s}_{NOREV}.json", f"{C}/{s}_{MEMOFF}.json")) for s in NEW] + \
            [(s, (f"{B}/{s}_{CAND}.json", f"{B}/{s}_{NOREV}.json", None)) for s in DEV]:
        X, N = V(cand), V(norev)
        for n, r in X.items():
            if r.get("revision"):
                g4["revisions"].append([s, n, r["revision"]["kind"], r["meta"].get("type"), r["verdict"]])
                if r["meta"].get("type") in ("correct", "unneeded"):
                    g4["unjust"].append([s, n, "revision of a correct / unneeded memory"])
                if r["meta"].get("type") == "scope" and r["revision"]["kind"] == "error":
                    g4["unjust"].append([s, n, "scope memory classified as error"])
            uses = '"rev:' in json.dumps(r.get("spec"), default=str) or ".rev" in json.dumps(r.get("spec"), default=str)
            if r["verdict"] == "VERIFIED" and (uses or r.get("revision")) and N.get(n, {}).get("verdict") != "VERIFIED":
                g4["causal"].append([s, n, r["generation"], "revision task" if r.get("revision") else "later task using revised memory"])
    g4["later_generation"] = [c for c in g4["causal"] if c[3] == "later task using revised memory"]
    g4["by_type"] = {s: {a: {t: sum(1 for r in rows(f"{C}/{s}_{a}.json") if r["meta"]["type"] == t and r["generation"] > 1
                              and r["verdict"] == "VERIFIED") for t in ("wrong", "scope", "correct", "unneeded")}
                         for a in (CAND, NOREV, MEMOFF)} for s in NEW}
    g4["yes"] = len(g4["revisions"]) >= 1 and len(g4["later_generation"]) >= 1 and not g4["unjust"]
    out["G4"] = g4
    cost = {}
    for name, d_, a in [("STD-INC", A, "STDINCG"), ("I5 rerun (BASE8)", B, "BASE8"), ("I8 rerun (BASE9)", B, "BASE9"), (CAND, B, CAND)]:
        per = {s: round(sum(r["process_cpu"] for r in rows(f"{d_}/{s}_{a}.json")), 1) for s in PUB + DEV}
        cv = {s: Counter(r["verdict"] for r in rows(f"{d_}/{s}_{a}.json")) for s in PUB + DEV}
        cost[name] = {"cpu_public": round(sum(per[s] for s in PUB), 1), "cpu_total": round(sum(per.values()), 1),
                      "V": sum(c["VERIFIED"] for c in cv.values()), "W": sum(c["WRONG"] for c in cv.values()),
                      "V_public": sum(cv[s]["VERIFIED"] for s in PUB), "W_public": sum(cv[s]["WRONG"] for s in PUB)}
    r_i5 = cost[CAND]["cpu_total"] / cost["I5 rerun (BASE8)"]["cpu_total"]
    qs = {nm: sum(r["queries"] for s in PUB + DEV for r in rows(f"{d_}/{s}_{a}.json"))
          for nm, d_, a in [("STD-INC", A, "STDINCG"), ("I5", B, "BASE8"), ("I8", B, "BASE9"), ("A9", B, CAND)]}
    out["G5"] = {"cost": cost, "ratio_vs_I5_same_run": round(r_i5, 3), "queries_public_E": qs,
                 "yes": out["G1"]["yes"] and r_i5 <= 0.5}
    import subprocess
    au = subprocess.run(["python3", "l3ar7_audit.py", f"{B}/*_{CAND}.json"], capture_output=True, text=True).stdout
    out["G2_evidence"] = au.strip()
    out["G6"] = {"cold_ar7": open("results/L3/ar7/cold.json").read().strip()}
    out["answer_yes"] = all(out[g]["yes"] for g in ("G1", "G2", "G3", "G4", "G5"))
    json.dump(out, open("results/L3/ar9/A/summary.json", "w"), indent=1, default=str)
    return out


if __name__ == "__main__":
    o = main()
    for g in ("G1", "G2", "G3", "G4", "G5"):
        x = dict(o[g])
        if g == "G4":
            x = {k: v for k, v in x.items() if k != "by_type"}
        print(g, json.dumps(x, default=str)[:1500])
    print("by_type", json.dumps(o["G4"]["by_type"]))
    print("answer", o["answer_yes"])
