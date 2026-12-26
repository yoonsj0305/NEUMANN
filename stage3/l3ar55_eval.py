"""AR55 evaluation (contract results/L3/L3_AR55_CONTRACT.md). Reads runs only."""
import json, math, collections
A = "results/L3/ar55/runs"
F1 = json.load(open(f"{A}/F1.json")); F2 = json.load(open(f"{A}/F2.json")); F3 = json.load(open(f"{A}/F3.json"))
C = {e["name"].split("-")[1]: e for e in json.load(open(f"{A}/F55R_C29R.json"))}
V = lambda r: r["verdict"] == "VERIFIED"
out = {}
by = collections.defaultdict(dict)
for r in F1:
    by[r["arm"]][r["name"]] = r
sv = {a: sum(map(V, R.values())) for a, R in by.items()}; sv["C29R"] = sum(1 for e in C.values() if e["verdict"] == "VERIFIED")
wr = {a: sum(r["verdict"] == "WRONG" for r in R.values()) for a, R in by.items()}; wr["C29R"] = sum(1 for e in C.values() if e["verdict"] == "WRONG")
N = len(by["STD"])
both = [n for n in by["D55"] if V(by["D55"][n]) and V(by["STDSELF"][n])]
out["F1"] = {"N": N, "solved": sv, "wrong": wr, "cpu": {a: round(sum(r["cpu"] for r in R.values()), 1) for a, R in by.items()},
             "same_solved_D55_vs_STDSELF": [len(both), round(sum(by["D55"][n]["cpu"] for n in both), 2), round(sum(by["STDSELF"][n]["cpu"] for n in both), 2)],
             "F1a": sv["STDSELF"] - sv["STD"] >= 0.2 * N, "F1b": sv["D55"] - sv["STD"] >= 0.2 * N}
def slope(rows, arm):
    c = {L: [r["cpu"] for r in rows if r["arm"] == arm and r["L"] == L] for L in (10, 40, 160)}
    m = {L: sum(v) / len(v) for L, v in c.items()}
    s = {L: sum(V(r) for r in rows if r["arm"] == arm and r["L"] == L) for L in (10, 40, 160)}
    return m, s, math.log(m[160] / max(m[10], 1e-6)) / math.log(16)
m1, s1, k1 = slope(F2, "C1"); m2, s2, k2 = slope(F2, "OPS")
out["F2"] = {"C1": {"mean_cpu": {L: round(v, 3) for L, v in m1.items()}, "solved": s1, "slope": round(k1, 3)},
             "OPS": {"mean_cpu": {L: round(v, 3) for L, v in m2.items()}, "solved": s2, "slope": round(k2, 3)},
             "F2a": k1 <= 1.2 and s1[160] >= s1[10] - 1, "F2b": k2 >= 1.5 or s2[160] <= 0.7 * s2[10]}
g = {c: [r for r in F3 if r["cond"] == c] for c in ("informative", "uninformative", "none")}
mc = {c: sum(r["cpu"] for r in R) / len(R) for c, R in g.items()}
ss = {c: sum(map(V, R)) for c, R in g.items()}
out["F3"] = {"mean_cpu": {c: round(v, 3) for c, v in mc.items()}, "solved": ss, "wrong": {c: sum(r["verdict"] == "WRONG" for r in R) for c, R in g.items()},
             "F3a": mc["informative"] <= 0.1 * mc["none"], "F3b": mc["uninformative"] >= 0.5 * mc["none"] and ss["uninformative"] <= ss["none"] + 2}
out["survives"] = all(out[f][k] for f, k in (("F1", "F1a"), ("F1", "F1b"), ("F2", "F2a"), ("F2", "F2b"), ("F3", "F3a"), ("F3", "F3b")))
for k, v in out.items():
    print(k, json.dumps(v))
json.dump(out, open("results/L3/ar55/summary.json", "w"), indent=1)
