"""AR4: judge a dev196 run against the SR8 certified set (184). Usage: python3 l3ar4_dev196.py <dir> <tag>"""
import json, sys, os
from collections import Counter
import l3s15_judge as J


def judge(d, tag):
    base = {(r["domain"], r["family"], r["seed"]) for r in json.load(open("results/L3/sr8/evaluation.json"))
            if r["arm"] == "E" and r["outcome"] == "VERIFIED"}
    out, recs = {}, {}
    for dom in ("nat", "list", "rel"):
        p = f"{d}/dev196_{tag}_{dom}.json"
        if not os.path.exists(p):
            continue
        for k, r in json.load(open(p))["results"].items():
            f, sd = k.split("|")
            key = (dom, f, sd)
            recs[key] = r
            out[key] = (J.judge(dom, f, sd, r["spec"]) if r["spec"] else
                        ("UNKNOWN" if (r.get("status") or "").startswith("UNKNOWN") else "UNSOLVED"))
    V = {k for k, v in out.items() if v == "VERIFIED"}
    lost = sorted(base - V)
    res = {"n": len(out), "outcomes": dict(Counter(out.values())), "base": len(base), "base_kept": len(base & V),
           "lost": [[*k, out.get(k), (recs.get(k) or {}).get("status"), (recs.get(k) or {}).get("cpu")] for k in lost],
           "wrong": sorted([list(k) for k, v in out.items() if v == "WRONG"]),
           "new_verified": sorted([list(k) for k in V - base]),
           "budget_hits": sum(1 for r in recs.values() if r.get("cpu_budget_hit")),
           "max_cpu": max([r.get("cpu") or 0 for r in recs.values()] or [0]),
           "total_cpu": round(sum(r.get("cpu") or 0 for r in recs.values()), 1)}
    json.dump(res, open(f"{d}/judged_{tag}.json", "w"), indent=1)
    return res


if __name__ == "__main__":
    r = judge(sys.argv[1], sys.argv[2])
    print(json.dumps({k: v for k, v in r.items() if k not in ("new_verified",)}, indent=1)[:4000])
