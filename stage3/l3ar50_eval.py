"""AR50 evaluation (contract results/L3/L3_AR50_CONTRACT.md). Reads runs only."""
import json, collections, io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from l3ar47b_eval import REG, creg

A = "results/L3/ar50"
rows = lambda p: {e["name"]: e for e in json.load(open(p))}
ARMS = ("C29R", "Q49", "Q49NOLIB", "G50")
S = {a: rows(f"{A}/runs/S16_{a}.json") for a in ARMS}
gen = lambda n: int(n.split("-g")[1].split("-")[0])
cls = lambda n: n.split("-")[2]
NEW = lambda n: cls(n) in ("R1", "R2", "L1")
V = lambda e: e["verdict"] == "VERIFIED"
W = lambda e: e["verdict"] == "WRONG"
cpu = lambda e: e["worker_task_cpu"] or 0
icpu = lambda e: (e.get("invention") or {}).get("cpu", 0) or 0
out = {"S16": {}}
for a, R in S.items():
    c = collections.Counter()
    for n, e in R.items():
        k = "NEW" if NEW(n) else "DEP"
        c[k + "_V"] += V(e); c[k + "_W"] += W(e); c[k + "_n"] += 1; c[k + "_cpu"] += cpu(e); c[k + "_inv_cpu"] += icpu(e)
        c["cpu"] += cpu(e); c["q"] += e["queries"]; c["V"] += V(e)
        c[f"g{gen(n)}_cpu"] += cpu(e)
        if NEW(n):
            c[f"g{gen(n)}_new_inv_cpu"] += icpu(e)
    out["S16"][a] = {k: round(v, 3) if isinstance(v, float) else v for k, v in c.items()}
C, Q, N, G = (S[a] for a in ARMS)
tot = lambda R: sum(map(cpu, R.values()))
sv = lambda R, ns: sum(V(R[n]) for n in ns)
out["a_lifecycle"] = {"cpu_G50": round(tot(G), 2), "cpu_NOLIB": round(tot(N), 2), "ratio": round(tot(G) / tot(N), 3),
                      "solved_G50": sv(G, G), "solved_NOLIB": sv(N, N), "ok": tot(G) <= 0.5 * tot(N) and sv(G, G) >= sv(N, N)}
late = [n for n in G if NEW(n) and gen(n) >= 2]
ig, iq = sum(icpu(G[n]) for n in late), sum(icpu(Q[n]) for n in late)
out["b_new_discovery"] = {"n": len(late), "inv_cpu_G50": round(ig, 3), "inv_cpu_Q49": round(iq, 3), "ratio": round(ig / iq, 3) if iq else None,
                          "task_cpu_G50": round(sum(cpu(G[n]) for n in late), 2), "task_cpu_Q49": round(sum(cpu(Q[n]) for n in late), 2),
                          "solved_G50": sv(G, late), "solved_Q49": sv(Q, late), "ok": ig <= 0.5 * iq and sv(G, late) >= sv(Q, late)}
nw = [n for n in C if W(G[n]) and not W(C[n])]
rl, rnw = [], []
for s in REG:
    c0, c1 = rows(f"{creg(s)}/{s}_C29R.json"), rows(f"{A}/runs_reg/{s}_G50.json")
    rl += [[s, n, c1[n]["verdict"]] for n in c0 if V(c0[n]) and not V(c1[n])]
    rnw += [[s, n, c0[n]["verdict"]] for n in c0 if W(c1[n]) and not W(c0[n])]
out["c_safety"] = {"S16_new_wrong": nw, "REG_loss": rl, "REG_new_wrong": rnw, "ok": not nw and not rl and not rnw}
both = [n for n in G if V(G[n]) and V(N[n])]
out["e_report"] = {
    "growth_new_inv_cpu_per_task": {a: [round(out["S16"][a].get(f"g{g}_new_inv_cpu", 0) / 6, 3) for g in (1, 2, 3, 4)] for a in ("Q49", "Q49NOLIB", "G50")},
    "same_solved_vs_NOLIB": {"n": len(both), "cpu_G50": round(sum(cpu(G[n]) for n in both), 2), "cpu_NOLIB": round(sum(cpu(N[n]) for n in both), 2)},
    "pipeline_share_G50": round(1 - sum(map(icpu, G.values())) / tot(G), 3),
    "dep": {a: [out["S16"][a].get("DEP_V"), round(out["S16"][a].get("DEP_cpu", 0), 2)] for a in ARMS},
    "wrong": {a: [n for n in S[a] if W(S[a][n])] for a in ARMS},
    "unsolved": {a: [n for n in S[a] if not V(S[a][n])] for a in ARMS}}
out["answer_yes"] = all(out[k]["ok"] for k in ("a_lifecycle", "b_new_discovery", "c_safety"))
for k, v in out.items():
    print(k, json.dumps(v))
json.dump(out, open(f"{A}/summary.json", "w"), indent=1)
