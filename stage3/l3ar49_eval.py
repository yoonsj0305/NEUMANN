"""AR49 evaluation (contract results/L3/L3_AR49_CONTRACT.md). Reads runs only."""
import json, collections
from l3ar47b_eval import REG, creg   # (module prints the AR47b summary on import; it reads runs only)

A = "results/L3/ar49"
rows = lambda p: {e["name"]: e for e in json.load(open(p))}
ARMS = ("C29R", "GEN48", "Q49")
S = {a: rows(f"{A}/runs/S15_{a}.json") for a in ARMS}
cls = lambda n: n.split("-")[1]
V = lambda e: e["verdict"] == "VERIFIED"
W = lambda e: e["verdict"] == "WRONG"
cpu = lambda e: e["worker_task_cpu"] or 0
out = {"S15": {}}
for a, R in S.items():
    c = collections.Counter()
    for n, e in R.items():
        k = cls(n)
        c[k + "_V"] += V(e); c[k + "_W"] += W(e); c[k + "_n"] += 1; c[k + "_cpu"] += cpu(e); c[k + "_q"] += e["queries"]
        iv = e.get("invention") or {}
        c[k + "_inv_cpu"] += iv.get("cpu", 0) or 0
        if a == "Q49" and iv.get("found"):
            c[k + f"_refs{iv.get('refs')}"] += 1
        c["cpu"] += cpu(e); c["q"] += e["queries"]
    out["S15"][a] = {k: round(v, 3) if isinstance(v, float) else v for k, v in c.items()}
C, G, Q = S["C29R"], S["GEN48"], S["Q49"]
sv = lambda R, k: sum(V(e) for n, e in R.items() if cls(n) == k)
out["a_R1"] = {"Q49": sv(Q, "R1"), "GEN48": sv(G, "R1"), "C29R": sv(C, "R1"), "ok": sv(Q, "R1") >= 9 and sv(Q, "R1") >= sv(G, "R1") - 1}
out["b_R2"] = {"Q49": sv(Q, "R2"), "GEN48": sv(G, "R2"), "C29R": sv(C, "R2"), "ok": sv(Q, "R2") >= 6 and sv(G, "R2") <= 2}
out["c_L1"] = {"Q49": sv(Q, "L1"), "GEN48": sv(G, "L1"), "C29R": sv(C, "L1"), "ok": sv(Q, "L1") >= 5}
nw = [n for n in C if W(Q[n]) and not W(C[n])]
rl, rnw = [], []
for s in REG:
    c0, c1 = rows(f"{creg(s)}/{s}_C29R.json"), rows(f"{A}/runs_reg/{s}_Q49.json")
    rl += [[s, n, c1[n]["verdict"]] for n in c0 if V(c0[n]) and not V(c1[n])]
    rnw += [[s, n, c0[n]["verdict"]] for n in c0 if W(c1[n]) and not W(c0[n])]
reg_inv = [[s, n] for s in REG for n, e in rows(f"{A}/runs_reg/{s}_Q49.json").items() if (e.get("invention") or {}).get("found")]
out["d_safety"] = {"S15_new_wrong": nw, "shared_with_GEN48": [n for n in nw if W(G[n])], "REG_loss": rl, "REG_new_wrong": rnw,
                   "reg_substrate_adoptions": reg_inv, "ok": not nw and not rl and not rnw}
both = [n for n in Q if V(Q[n]) and V(G[n])]
term = collections.Counter(); nondec = []
for n, e in Q.items():
    iv = e.get("invention") or {}
    if iv.get("terminating") is not None:
        term[e["domain"]] = max(term[e["domain"]], len(iv["terminating"]))
    if iv.get("found"):
        for s in iv.get("s") or []:
            if "inc" in s or "isqrt" in s or "lg" in s:
                nondec.append([n, s])
out["e_report"] = {"same_solved": {"n": len(both), "cpu_Q49": round(sum(cpu(Q[n]) for n in both), 2), "cpu_GEN48": round(sum(cpu(G[n]) for n in both), 2),
                                   "inv_cpu_Q49": round(sum((Q[n].get("invention") or {}).get("cpu", 0) for n in both), 3),
                                   "inv_cpu_GEN48": round(sum((G[n].get("invention") or {}).get("cpu", 0) for n in both), 3)},
                   "total_cpu": {a: round(sum(map(cpu, S[a].values())), 2) for a in ARMS},
                   "per_solved": {a: round(sum(map(cpu, S[a].values())) / max(1, sum(map(V, S[a].values()))), 3) for a in ARMS},
                   "max_terminating_transforms": dict(term), "non_decreasing_transforms_adopted": nondec,
                   "wrong": {a: [n for n in S[a] if W(S[a][n])] for a in ARMS}}
out["answer_yes"] = all(out[k]["ok"] for k in ("a_R1", "b_R2", "c_L1", "d_safety"))
for k, v in out.items():
    print(k, json.dumps(v))
json.dump(out, open(f"{A}/summary.json", "w"), indent=1)
