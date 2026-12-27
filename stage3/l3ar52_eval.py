"""AR52 evaluation (contract results/L3/L3_AR52_CONTRACT.md). Reads runs only."""
import json, collections, io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from l3ar47b_eval import REG, creg

A = "results/L3/ar52"
rows = lambda p: {e["name"]: e for e in json.load(open(p))}
ARMS = ("C29R", "Q49NOLIB", "Q49", "I51S", "G51S", "G52")
S = {a: rows(f"{A}/runs/S18_{a}.json") for a in ARMS}
CON = {}
for a in ARMS:
    try:
        CON[a] = json.load(open(f"{A}/runs/S18_{a}_consolidation.json"))
    except FileNotFoundError:
        CON[a] = []
V = lambda e: e["verdict"] == "VERIFIED"
W = lambda e: e["verdict"] == "WRONG"
cpu = lambda e: e["worker_task_cpu"] or 0
gen = lambda n: int(n.split("-g")[1].split("-")[0])
G = range(1, 7)
gcpu = lambda a, g: sum(cpu(e) for n, e in S[a].items() if gen(n) == g) + sum(c.get("cpu", 0) or 0 for c in CON[a] if c.get("gen") == g)
gsv = lambda a, g: sum(V(e) for n, e in S[a].items() if gen(n) == g)
life = lambda a: sum(gcpu(a, g) for g in G)
sv = lambda a: sum(map(V, S[a].values()))
out = {"S18": {a: {"solved": sv(a), "lifecycle_cpu": round(life(a), 2), "consolidation_cpu": round(sum(c.get("cpu", 0) or 0 for c in CON[a]), 2),
                   "gen_cpu": [round(gcpu(a, g), 2) for g in G], "gen_solved": [gsv(a, g) for g in G], "queries": sum(e["queries"] for e in S[a].values()),
                   "wrong": [n for n in S[a] if W(S[a][n])],
                   "improvements": sum(1 for c in CON[a] for l in c.get("log", []) if l.get("cost_after") is not None)} for a in ARMS}}
out["a_lifecycle"] = {"G52": round(life("G52"), 2), "NOLIB": round(life("Q49NOLIB"), 2), "ratio": round(life("G52") / life("Q49NOLIB"), 3),
                      "solved": [sv("G52"), sv("Q49NOLIB")], "ok": life("G52") <= 0.5 * life("Q49NOLIB") and sv("G52") >= sv("Q49NOLIB")}
bad = [g for g in range(2, 7) if gcpu("G52", g) > gcpu("Q49NOLIB", g) or gsv("G52", g) < gsv("Q49NOLIB", g)]
out["b_sustained"] = {"generations_failing": bad, "ok": not bad}
out["c_own_improvement"] = {"I51S": round(life("I51S"), 2), "Q49": round(life("Q49"), 2), "solved": [sv("I51S"), sv("Q49")],
                            "improvements_I51S": out["S18"]["I51S"]["improvements"], "ok": life("I51S") <= life("Q49") and sv("I51S") >= sv("Q49")}
C, X = S["C29R"], S["G52"]
nw = [n for n in C if W(X[n]) and not W(C[n])]
rl, rnw = [], []
for s in REG:
    c0, c1 = rows(f"{creg(s)}/{s}_C29R.json"), rows(f"{A}/runs_reg/{s}_G52.json")
    rl += [[s, n, c1[n]["verdict"]] for n in c0 if V(c0[n]) and not V(c1[n])]
    rnw += [[s, n, c0[n]["verdict"]] for n in c0 if W(c1[n]) and not W(c0[n])]
out["d_safety"] = {"S18_new_wrong": nw, "REG_loss": rl, "REG_new_wrong": rnw, "ok": not nw and not rl and not rnw}
dis = collections.Counter((e.get("discrimination") or {}).get("outcome") for e in X.values() if e.get("discrimination"))
regdis = collections.Counter((e.get("discrimination") or {}).get("outcome") for s in REG for e in rows(f"{A}/runs_reg/{s}_G52.json").values() if e.get("discrimination"))
out["e_report"] = {"discrimination_S18": dict(dis), "discrimination_queries_S18": sum((e.get("discrimination") or {}).get("queries", 0) for e in X.values()),
                   "discrimination_REG": dict(regdis), "G52_vs_G51S": round(life("G52") / life("G51S"), 3), "G51S_vs_NOLIB": round(life("G51S") / life("Q49NOLIB"), 3),
                   "switched": [n for n, e in X.items() if (e.get("discrimination") or {}).get("outcome") == "switched"]}
out["answer_yes"] = all(out[k]["ok"] for k in ("a_lifecycle", "b_sustained", "c_own_improvement", "d_safety"))
for k, v in out.items():
    print(k, json.dumps(v))
json.dump(out, open(f"{A}/summary.json", "w"), indent=1)
