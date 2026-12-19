"""SR18 evaluator (contract results/L3/L3_SR18_CONTRACT.md)."""
import hashlib, json, os, re
from collections import Counter
import l3s7_axiom as S7, l3s15_judge as J

DOMS = ("nat", "list", "rel")
LAMBDAS = (0, 0.001, 0.015, 0.1, 1)


def arm(fmt):
    res = {}
    for d in DOMS:
        for k, r in json.load(open(fmt.format(d=d)))["results"].items():
            f, s = k.split("|"); res[(d, f, s)] = r
    o = {k: J.judge(k[0], k[1], k[2], r["spec"]) for k, r in res.items()}
    q = sum(c["queries"] for r in res.values() for c in (r.get("critique") or []))
    cpu = sum(r["cpu"] for r in res.values())
    return {"wrong": sum(v == "WRONG" for v in o.values()), "verified": sum(v == "VERIFIED" for v in o.values()),
            "unsolved": sum(v == "UNSOLVED" for v in o.values()), "learn_cpu": round(cpu, 1), "queries": q,
            "critique_cpu": round(sum(r.get("critique_cpu", 0) for r in res.values()), 1),
            "J": {str(l): round(cpu + l * q, 1) for l in LAMBDAS}, "wrong_list": sorted("|".join(k) for k, v in o.items() if v == "WRONG"),
            "refuted_correct": sorted("|".join(k) for k, r in res.items() if any(c["refuted"] for c in r.get("critique") or []) and o[k] == "VERIFIED"),
            "_o": o}


base = {(r["domain"], r["family"], r["seed"]) for r in json.load(open("results/L3/sr8/evaluation.json")) if r["arm"] == "E" and r["outcome"] == "VERIFIED"}
F = {"none": arm("results/L3/sr16/runs/DFU_{d}.json"), "B": arm("results/L3/sr16/runs/DBFU_{d}.json"),
     "A": arm("results/L3/sr17/runs/DAFU_{d}.json"), "N": arm("results/L3/sr18/runs/DNFU_{d}.json"), "E": arm("results/L3/sr18/runs/DEFU_{d}.json")}
full = arm("results/L3/sr18/runs/DEU_{d}.json")
Vfull = {k for k, v in full["_o"].items() if v == "VERIFIED"}
pf = None
paths = [f"results/L3/pf1/pf1_{d}_sr18EU.json" for d in DOMS]
if all(os.path.exists(p) for p in paths):
    rows = [x for p in paths for run in json.load(open(p))["runs"] for x in run["rows"]]
    pf = {"outcomes": dict(Counter(x["outcome"] for x in rows)), "learn_cpu": round(sum(x["learn_cpu"] for x in rows), 1),
          "queries": sum(c.get("queries") or 0 for x in rows for c in x.get("critique", []))}
E, A, B = F["E"], F["A"], F["B"]
names = [f for _, f in S7.PAIRS] + [f for _, f in S7.MAN["disqualified"]]
hits = [n for n in names if re.search(r"\b" + re.escape(n) + r"\b", open("l3s18_axiom.py").read())]
frozen = "/home/claude/neumann/deploy/neumann_worker_sr12"
fh = {fn: hashlib.sha256(open(os.path.join(frozen, fn), "rb").read()).hexdigest() for fn in sorted(os.listdir(frozen)) if fn.endswith(".py")}
out = {"F": {k: {x: v[x] for x in v if x != "_o"} for k, v in F.items()},
       "M1": {"wrong_E": E["wrong"], "min_AB": min(A["wrong"], B["wrong"]), "queries_E": E["queries"], "queries_B": B["queries"],
              "yes": E["wrong"] <= min(A["wrong"], B["wrong"]) and E["queries"] <= 0.1 * B["queries"]},
       "M2": {"verified": len(Vfull), "base_kept": base <= Vfull, "wrong": full["wrong"], "refuted_correct": full["refuted_correct"],
              "learn_cpu": full["learn_cpu"], "queries": full["queries"]},
       "M3": pf,
       "M4": {"common_descendant_dev1_E": E["_o"].get(("rel", "common_descendant", "dev1"))},
       "G": {"family_names": hits, "frozen_ok": hashlib.sha256(json.dumps(fh, sort_keys=True).encode()).hexdigest() == "0b829406865827e89047a6d958ed501c7f2916b686dcc8cddc6f1040ca6972aa"}}
json.dump(out, open("results/L3/sr18/summary.json", "w"), indent=1, default=str, ensure_ascii=False)
print(json.dumps(out, indent=1, default=str, ensure_ascii=False))
