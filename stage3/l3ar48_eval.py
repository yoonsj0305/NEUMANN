"""AR48 evaluation (contract results/L3/L3_AR48_CONTRACT.md). Reads runs only."""
import json, collections
import loop3, loop2
from l3ar47b_eval import REG, creg

A = "results/L3/ar48"
rows = lambda p: {e["name"]: e for e in json.load(open(p))}
ARMS = ("C29R", "T48", "NOSRC48", "X48", "GEN48")
S = {a: rows(f"{A}/runs/S14_{a}.json") for a in ARMS}
cls = lambda n: n.split("-")[1][0]
V = lambda e: e["verdict"] == "VERIFIED"
cpu = lambda e: e["worker_task_cpu"] or 0
out = {"S14": {}}
for a, R in S.items():
    c = collections.Counter()
    for n, e in R.items():
        k = cls(n)
        c[k + "_V"] += V(e); c[k + "_W"] += e["verdict"] == "WRONG"; c[k + "_n"] += 1
        c[k + "_cpu"] += cpu(e); c[k + "_q"] += e["queries"]
        iv = e.get("invention") or {}
        c[k + "_inv_cpu"] += iv.get("cpu", 0) or 0
        c[k + "_inv_prep_cpu"] += iv.get("prep_cpu", 0) or 0
        c[k + "_gate"] += bool(iv.get("gate"))
        if iv.get("measure_rank"):
            c[k + "_rank_sum"] += iv["measure_rank"]; c[k + "_found"] += 1
        c["cpu"] += cpu(e); c["q"] += e["queries"]
    out["S14"][a] = {k: round(v, 3) if isinstance(v, float) else v for k, v in c.items()}
T, N, X, G, C = (S[a] for a in ARMS[1:] + ARMS[:1]) if False else (S["T48"], S["NOSRC48"], S["X48"], S["GEN48"], S["C29R"])
sv = lambda R, k=None: sum(V(e) for n, e in R.items() if k is None or cls(n) == k)
sc = lambda R, k: sum(cpu(e) for n, e in R.items() if cls(n) == k)


def beats(k):
    a, b = sv(T, k), sv(G, k)
    return a >= b + 3 or (a >= b and sc(T, k) <= 0.6 * sc(G, k))


out["a_removal"] = {"T48": sv(T), "NOSRC48": sv(N), "X48": sv(X), "ok": sv(T) - sv(N) >= 6 and sv(X) <= sv(N) + 1}
out["b_beyond_declared"] = {"H_solved_T48": sv(T, "H"), "H_solved_GEN48": sv(G, "H"), "H_cpu_T48": round(sc(T, "H"), 2),
                            "H_cpu_GEN48": round(sc(G, "H"), 2), "ratio": round(sc(T, "H") / sc(G, "H"), 3), "ok": beats("H")}
out["c_specificity"] = {"D_solved_T48": sv(T, "D"), "D_solved_GEN48": sv(G, "D"), "D_cpu_T48": round(sc(T, "D"), 2),
                        "D_cpu_GEN48": round(sc(G, "D"), 2), "T48_beats_GEN48_on_D": beats("D"), "ok": not beats("D")}
nw = [n for n in C if T[n]["verdict"] == "WRONG" and C[n]["verdict"] != "WRONG"]
rl, rnw = [], []
for s in REG:
    c0, c1 = rows(f"{creg(s)}/{s}_C29R.json"), rows(f"{A}/runs_reg/{s}_T48.json")
    rl += [[s, n, c1[n]["verdict"]] for n in c0 if V(c0[n]) and not V(c1[n])]
    rnw += [[s, n, c0[n]["verdict"]] for n in c0 if c1[n]["verdict"] == "WRONG" and c0[n]["verdict"] != "WRONG"]
reg_list_inv = sum(1 for s in REG for e in rows(f"{A}/runs_reg/{s}_T48.json").values() if (e.get("invention") or {}).get("found") and e["domain"] == "list")
out["d_safety"] = {"S14_new_wrong": nw, "REG_loss": rl, "REG_new_wrong": rnw, "reg_list_inventions": reg_list_inv,
                   "ok": not nw and not rl and not rnw}
both = [n for n in T if V(T[n]) and V(G[n])]
SRC_CPU, SRC_INV = 46.32, 0.57                       # S13 I47b run (AR47b summary_b.json)
out["e_report"] = {
    "same_solved": {"n": len(both), "cpu_T48": round(sum(cpu(T[n]) for n in both), 2), "cpu_GEN48": round(sum(cpu(G[n]) for n in both), 2),
                    "inv_cpu_T48": round(sum((T[n].get("invention") or {}).get("cpu", 0) for n in both), 3),
                    "inv_cpu_GEN48": round(sum((G[n].get("invention") or {}).get("cpu", 0) for n in both), 3)},
    "total_with_acquisition": {"T48": round(sum(map(cpu, T.values())) + SRC_CPU, 2), "T48_inv_only_acq": round(sum(map(cpu, T.values())) + SRC_INV, 2),
                               "GEN48": round(sum(map(cpu, G.values())), 2), "NOSRC48": round(sum(map(cpu, N.values())), 2),
                               "C29R": round(sum(map(cpu, C.values())), 2)},
    "per_solved": {a: round(sum(map(cpu, S[a].values())) / max(1, sv(S[a])), 3) for a in ARMS},
}
loop3.set_dom("rel")
import l3s7_axiom as S7, l3s5_axiom as Xs, random
r = random.Random(1)
xs = [(n, r.getrandbits(n * n)) for n in range(1, 7) for _ in range(5)]
dec = []
for t, s in S7.syntactic_terms(["x"], 2):
    if t == "x":
        continue
    try:
        if all(isinstance(v := loop2.safe(t, x, []), tuple) and v[0] < x[0] for x in xs):
            dec.append(t)
    except Exception:
        pass
out["e_report"]["rel_decreasing_measures"] = len(dec)
out["answer_yes"] = all(out[k]["ok"] for k in ("a_removal", "b_beyond_declared", "c_specificity", "d_safety"))
for k, v in out.items():
    print(k, json.dumps(v))
json.dump(out, open(f"{A}/summary.json", "w"), indent=1)
