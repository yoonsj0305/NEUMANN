"""AR54: re-score OEIS rows with the corrected judged set (only revealed labels are excluded). Reads rows only."""
import json, sys, loop3
import l3s7_axiom as S7, l3s5_axiom as X, l3ar_harness as H, l3ar53_lineages as L53, l3std53 as STD
def tup(v):
    return tuple(tup(a) for a in v) if isinstance(v, list) else v
def rescore(which, path, kind):
    tasks = {t.name: t for t in L53.tasks(H.T, which)}
    out = {}
    for r in json.load(open(path)):
        t = tasks[r["name"]]; loop3.set_dom("nat")
        seen = {x for x, _ in t._fit()} | {tup(x) for x, y in (r.get("trace") or []) if y is not None}
        if kind == "engine":
            sp = r.get("spec")
            if r["verdict"] in ("UNKNOWN", "UNSUPPORTED", "DEFECT") or sp is None:
                out[r["name"]] = r["verdict"] if sp is None else r["verdict"]; continue
            p = S7.predictor(S7._norm(sp))
            f = lambda x: p(x)
        else:
            if not r.get("term"):
                out[r["name"]] = "UNSOLVED"; continue
            tt = X._lit(r["term"])
            f = lambda x: STD.evaluate(tt, x, [])
        v = "VERIFIED"
        for x in t._hidden(seen):
            try:
                ok = f(x) == t.function(x)
            except Exception:
                ok = False
            if not ok:
                v = "WRONG"; break
        out[r["name"]] = v
    return out
if __name__ == "__main__":
    import collections
    res = {}
    for which, path, kind in [("OEIS53", "results/L3/ar53/runs/OEIS53_C29R.json", "engine"), ("OEIS53", "results/L3/ar53/runs/OEIS53_N53.json", "engine"),
                              ("OEIS53", "results/L3/ar53/runs_fix/OEIS53_STD.json", "std"), ("OEIS53", "results/L3/ar54/dev4/OEIS53_M54S.json", "engine")]:
        o = rescore(which, path, kind); res[path] = o
        print(path, dict(collections.Counter(o.values())), "V", sorted(k[7:] for k, v in o.items() if v == "VERIFIED"), "W", sorted(k[7:] for k, v in o.items() if v == "WRONG"))
    json.dump(res, open("results/L3/ar53/rescore_oeis.json", "w"), indent=1)
