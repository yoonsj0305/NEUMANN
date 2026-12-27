"""AR40 step 1: did the evidence C39 had at S3-0-g3 already contradict the wrong memory? (no run; reads AR39 records)"""
import json
import l3ar25_domain as D, l3ar4_ss as SS
X, S7 = SS.X, SS.S7
T = [t for t in D.tasks_of("S3") if t.name == "S3-0-g3"][0]
fit = [tuple(p) for p in T._fit()]
rows = {a: [r for r in json.load(open(f"results/L3/ar39/runs/S3_{a}.json")) if r["name"] == "S3-0-g3"][0] for a in ("C29R", "C39")}
G = {"form": "L2", "t": "('dec', ('sq', ('dec', 'x')))", "size": 3}            # stored H1 (wrong)
T1 = {"form": "L2", "t": "('dbl', ('mul', 'x', ('half', ('dec', 'x'))))", "size": 4}


def rel(pts, M):
    Q = [x for x, _ in pts]; ys = tuple(y for _, y in pts); p = S7.predictor(M); zs = tuple(SS._safe(p, q) for q in Q)
    return [X._r(t) for t, s, v in X.matches([("u", tuple(Q)), ("r", zs)], lambda t, i: X.ev_xr(t, Q[i], zs[i]), 3, ys)
            if t not in ("u", "x")]


out = {}
for nm, pts in (("fit_only", fit), ("C39_trace_only", [tuple(p) for p in rows["C39"]["trace"]]),
                ("C39_all", fit + [tuple(p) for p in rows["C39"]["trace"]]),
                ("C29R_all", fit + [tuple(p) for p in rows["C29R"]["trace"]])):
    dis = [x for x, _ in pts if SS._safe(S7.predictor(G), x) != SS._safe(S7.predictor(T1), x)]
    out[nm] = {"points": len(pts), "memory_vs_truth_disagree": len(dis), "relations_over_memory": rel(pts, G)[:3],
               "relations_over_true_T1": rel(pts, T1)[:3]}
out["C39_g3_queries"] = rows["C39"]["queries_by_phase"]; out["C29R_g3_queries"] = rows["C29R"]["queries_by_phase"]
json.dump(out, open("results/L3/ar40/diag/step1.json", "w"), indent=1)
print(json.dumps(out, indent=1))
