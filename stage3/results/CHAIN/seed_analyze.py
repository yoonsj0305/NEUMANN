"""per-seed criteria: system X vs A2 (and vs L3); usage: seed_analyze.py <tagX> <tagL3> <tagA2> <logX> <logA2> [dupfile]"""
import json, re, sys
B = [0.1, 0.3, 1, 3, 10, 30, 60]
def load(tag, log=None):
    d = json.load(open(f"results/CHAIN/chain_admit1_order11_n24_top7_contract1_{tag}.json"))
    pk = proc = None
    if log:
        m = re.search(r"PEAK_RSS_MB ([\d.]+) WALL_S ([\d.]+) PROC_CPU_S ([\d.]+)", open(log).read())
        if m: pk, proc = float(m.group(1)), float(m.group(3))
    sol = d["solved"]; ok = {n for n, v in sol.items() if min(v["judge"].values()) >= 0.99}
    return dict(ok=ok, curve=[sum(1 for n in ok if sol[n]["cpu_loop"] <= b) for b in B], cpu=d["task_cpu_sum"], peak=pk, proc=proc)
tx, tl, ta, lx, la = sys.argv[1:6]
X, A = load(tx, lx), load(ta, la)
L = load(tl) if tl != "-" else None
dup = set()
if len(sys.argv) > 6:
    dup = {k for k, v in json.load(open(sys.argv[6])).items() if v and k.startswith("ind_")}
out = {"X_solved": len(X["ok"]), "A2_solved": len(A["ok"]), "L3_solved": len(L["ok"]) if L else None,
       "X_new": len(X["ok"] - dup), "A2_new": len(A["ok"] - dup), "n_dup": len(dup),
       "X_curve": X["curve"], "A2_curve": A["curve"], "X_cpu": X["cpu"], "A2_cpu": A["cpu"], "ratio": round(A["cpu"] / X["cpu"], 1),
       "X_peak": X["peak"], "A2_peak": A["peak"], "X_proc": X["proc"], "A2_proc": A["proc"]}
out["c1"] = len(X["ok"]) >= len(A["ok"]) and (L is None or len(X["ok"]) >= len(L["ok"]))
out["c2"] = X["cpu"] <= 0.01 * A["cpu"]
out["c3"] = all(x >= a for x, a in zip(X["curve"], A["curve"]))
out["c4"] = X["peak"] is not None and A["peak"] is not None and X["peak"] <= A["peak"]
print(json.dumps(out))
