"""SR17 evaluator (contract results/L3/L3_SR17_CONTRACT.md)."""
import hashlib, json, os, re
from collections import Counter
import l3s7_axiom as S7, l3s15_judge as J

DOMS = ("nat", "list", "rel")
LAMBDAS = (0, 0.001, 0.015, 0.1, 1)


def arm(path_fmt):
    res = {}
    for d in DOMS:
        for k, r in json.load(open(path_fmt.format(d=d)))["results"].items():
            f, s = k.split("|"); res[(d, f, s)] = r
    o = {k: J.judge(k[0], k[1], k[2], r["spec"]) for k, r in res.items()}
    q = sum(c["queries"] for r in res.values() for c in (r.get("critique") or []))
    cpu = sum(r["cpu"] for r in res.values())
    return {"wrong": sum(v == "WRONG" for v in o.values()), "verified": sum(v == "VERIFIED" for v in o.values()),
            "unsolved": sum(v == "UNSOLVED" for v in o.values()), "learn_cpu": round(cpu, 1), "queries": q,
            "critique_cpu": round(sum(r.get("critique_cpu", 0) for r in res.values()), 1),
            "J": {str(l): round(cpu + l * q, 1) for l in LAMBDAS}, "wrong_list": sorted("|".join(k) for k, v in o.items() if v == "WRONG")}


F = {"none DFU": arm("results/L3/sr16/runs/DFU_{d}.json"), "B DBFU": arm("results/L3/sr16/runs/DBFU_{d}.json"),
     "random DRFU": arm("results/L3/sr16/runs/DRFU_{d}.json"), "A DAFU": arm("results/L3/sr17/runs/DAFU_{d}.json")}
P = {p: arm("results/L3/sr17/runs/DPFU_p%s_{d}.json" % p) for p in ("0", "0.015", "1")}
p1 = {}
for p, r in P.items():
    a, b = F["A DAFU"], F["B DBFU"]
    best_j = min(a["J"][p], b["J"][p])
    jp = round(r["learn_cpu"] + float(p) * r["queries"], 1)
    p1[p] = {"wrong_P": r["wrong"], "wrong_min_AB": min(a["wrong"], b["wrong"]), "J_P": jp, "J_min_AB": best_j,
             "a": r["wrong"] <= min(a["wrong"], b["wrong"]), "b": jp <= 1.1 * best_j}
pf = {}
for tag in ("sr17P0", "sr17P1"):
    paths = [f"results/L3/pf1/pf1_{d}_{tag}.json" for d in DOMS]
    if all(os.path.exists(x) for x in paths):
        rows = [x for p in paths for run in json.load(open(p))["runs"] for x in run["rows"]]
        pf[tag] = {"outcomes": dict(Counter(x["outcome"] for x in rows)), "learn_cpu": round(sum(x["learn_cpu"] for x in rows), 1),
                   "queries": sum(c.get("queries") or 0 for x in rows for c in x.get("critique", []))}
names = [f for _, f in S7.PAIRS] + [f for _, f in S7.MAN["disqualified"]]
hits = [n for n in names if re.search(r"\b" + re.escape(n) + r"\b", open("l3s17_axiom.py").read())]
frozen = "/home/claude/neumann/deploy/neumann_worker_sr12"
fh = {fn: hashlib.sha256(open(os.path.join(frozen, fn), "rb").read()).hexdigest() for fn in sorted(os.listdir(frozen)) if fn.endswith(".py")}
budgets = {p: [m.get("budget") for d in DOMS for m in json.load(open(f"results/L3/sr17/runs/DPFU_p{p}_{d}.json"))["session"].values()] for p in P}
out = {"F_fixed": F, "F_priced": P, "P1": p1, "P1_all": all(v["a"] and v["b"] for v in p1.values()),
       "P2": pf, "G": {"family_names": hits, "frozen_ok": hashlib.sha256(json.dumps(fh, sort_keys=True).encode()).hexdigest() == "0b829406865827e89047a6d958ed501c7f2916b686dcc8cddc6f1040ca6972aa"},
       "budget_hist": budgets}
json.dump(out, open("results/L3/sr17/summary.json", "w"), indent=1, default=str, ensure_ascii=False)
print(json.dumps({k: v for k, v in out.items() if k != "budget_hist"}, indent=1, default=str, ensure_ascii=False))
