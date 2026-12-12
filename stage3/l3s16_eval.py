"""SR16 evaluator (contract results/L3/L3_SR16_CONTRACT.md): A (exact shared state), B (standard-first critique),
C (reduced observations), G. Usage: python3 l3s16_eval.py"""
import hashlib, json, os, re, time
from collections import Counter
import loop2, loop3, vkernel as VK, l3s5_axiom as X, l3s6_axiom as Z, l3s7_axiom as S7
import l3s15_judge as J, l3s16_axiom as C16

OUT = "results/L3/sr16"
DOMS = ("nat", "list", "rel")


def load(path):
    f = json.load(open(path))
    return f["results"], list(f["session"].values())


def table(arm):
    res, sess = {}, []
    for d in DOMS:
        r, s = load(f"{OUT}/runs/{arm}_{d}.json")
        res.update({(d,) + tuple(k.split("|")): v for k, v in r.items()}); sess += s
    return res, sess


def outcomes(res):
    return {k: J.judge(k[0], k[1], k[2], r["spec"]) for k, r in res.items()}


def same(a, b):
    return json.dumps(a, sort_keys=True, default=str) == json.dumps(b, sort_keys=True, default=str)


def exec_cpu(res, compose):
    X.COMPOSE = compose
    tot = 0.0
    for (d, f, s), r in res.items():
        if not r["spec"]:
            continue
        loop3.set_dom(d)
        D, _ = VK.domain(d, J.SPEC[d])
        p = S7.predictor(r["spec"])
        t0 = time.process_time()
        for x in D:
            p(x)
        tot += time.process_time() - t0
    X.COMPOSE = False
    return round(tot, 1)


def pf(tag):
    paths = [f"results/L3/pf1/pf1_{d}_{tag}.json" for d in DOMS]
    if not all(os.path.exists(p) for p in paths):
        return None
    return [(run["seed"], run["gen"], x) for p in paths for run in json.load(open(p))["runs"] for x in run["rows"]]


base = {(r["domain"], r["family"], r["seed"]) for r in json.load(open("results/L3/sr8/evaluation.json")) if r["arm"] == "E" and r["outcome"] == "VERIFIED"}
sr15 = {}
for d in DOMS:
    r, _ = load(f"results/L3/sr15/runs/DA_{d}.json")
    sr15.update({(d,) + tuple(k.split("|")): v for k, v in r.items()})
out = {}

# ---------------------------------------------------------------- A
dau, sess = table("DAU")
o_dau = outcomes(dau)
ident = sum(same(dau[k]["spec"], sr15[k]["spec"]) for k in sr15)
V = {k for k, o in o_dau.items() if o == "VERIFIED"}
out["A1"] = {"identical_to_SR15_DA": ident, "of": len(sr15), "verified": len(V), "base_kept": base <= V,
             "wrong": sum(o == "WRONG" for o in o_dau.values())}
a15, a16 = pf("sr15A"), pf("sr16AU")
if a15 and a16:
    k15 = {(s, g, x["family"]): x for s, g, x in a15}
    k16 = {(s, g, x["family"]): x for s, g, x in a16}
    diff = [k for k in k15 if k not in k16 or (k15[k]["outcome"], k15[k]["form"]) != (k16[k]["outcome"], k16[k]["form"])
            or ("spec" in k15[k] and "spec" in k16[k] and not same(k15[k]["spec"], k16[k]["spec"]))]
    out["A2"] = {"rows": len(k15), "differences": diff, "wrong": sum(x["outcome"] == "WRONG" for _, _, x in a16),
                 "learn_cpu_SR15": round(sum(x["learn_cpu"] for _, _, x in a15), 1), "learn_cpu_SR16": round(sum(x["learn_cpu"] for _, _, x in a16), 1)}
learn16 = round(sum(r["cpu"] for r in dau.values()), 1)
learn15 = round(sum(r["cpu"] for r in sr15.values()), 1)
out["A3"] = {"DAU_learn_cpu": learn16, "SR15_DA_learn_cpu": learn15, "SR12_D_learn_cpu": 647.7, "ratio_vs_SR15": round(learn16 / learn15, 3),
             "worker_cpu_sessions": round(sum(m["worker_cpu"] for m in sess), 1) if all("worker_cpu" in m for m in sess) else None,
             "critique_cpu": round(sum(r.get("critique_cpu", 0) for r in dau.values()), 1)}
t0 = time.process_time(); _ = [J.CACHE.clear(), outcomes(dau)]; ver = round(time.process_time() - t0, 1)
out["A4"] = {"learn": learn16, "execute_parse_each_step": exec_cpu(dau, False), "execute_parse_once": exec_cpu(dau, True),
             "verify_evaluator": ver, "SR15_learn": learn15}
out["A4"]["lifecycle_SR16"] = round(out["A4"]["learn"] + out["A4"]["execute_parse_once"] + ver, 1)
out["A4"]["lifecycle_SR15"] = round(learn15 + out["A4"]["execute_parse_each_step"] + ver, 1)

# ---------------------------------------------------------------- B
dbu, _ = table("DBU")
o_dbu = outcomes(dbu)
Vb = {k for k, o in o_dbu.items() if o == "VERIFIED"}
crit = [c for r in dbu.values() for c in (r.get("critique") or [])]
out["B1"] = {"verified": len(Vb), "base_kept": base <= Vb, "wrong": sum(o == "WRONG" for o in o_dbu.values()),
             "refuted_correct": [k for k, r in dbu.items() if any(c["refuted"] for c in r.get("critique") or []) and o_dbu[k] == "VERIFIED"],
             "states": dict(Counter((c.get("state") or {}).get("state") for c in crit))}
b16 = pf("sr16BU")
if b16:
    out["B2"] = {"rows": len(b16), "wrong": sum(x["outcome"] == "WRONG" for _, _, x in b16), "outcomes": dict(Counter(x["outcome"] for _, _, x in b16)),
                 "learn_cpu": round(sum(x["learn_cpu"] for _, _, x in b16), 1)}


class FitView:
    def __init__(self, b):
        self.base, self.fit, self.all = b, b.fit, list(b.fit)

    @property
    def queries(self):
        return self.base.queries

    def y(self, v):
        return self.base.y(v)


rows = []
law = json.load(open("results/L3/pf1/cycle_edges_wrong_law.json"))
items = [("rel", "cycle_edges", s, law, "obs", "pf1") for s in ("dev1", "dev2", "dev3", "dev4")]
items += [("nat", e["family"], "dev1", e["spec"], "fit", "mod3") for e in json.load(open("results/L3/sr14/pool_fit_nat.json"))["pool"]]
for dd in DOMS:
    items += [(dd, e["family"], "dev1", e["spec"], "fit", "P1_fit") for e in json.load(open(f"results/L3/sr15/pool_{dd}.json"))["pool_fit"]]
    items += [(dd, e["family"], "dev1", e["spec"], "fit", "P3_fit") for e in json.load(open(f"results/L3/sr15/aux_{dd}.json"))["pool_fit"]]
for dd, fam, seed, spec, view, kind in items:
    loop3.set_dom(dd)
    b = Z.ObsB(dd, fam, seed); obs = b if view == "obs" else FitView(b)
    c = C16.critique_std(spec, obs, dd)
    rows.append({"kind": kind, "domain": dd, "family": fam, "refuted": c["refuted"], "state": c["state"]["state"], "cpu": c["cpu"], "queries": c["queries"]})
out["B3"] = {k: {"n": sum(r["kind"] == k for r in rows), "refuted": sum(r["refuted"] for r in rows if r["kind"] == k)} for k in ("pf1", "mod3", "P1_fit", "P3_fit")}
out["B4"] = {"critique_cpu_DBU": round(sum(r.get("critique_cpu", 0) for r in dbu.values()), 1), "critique_cpu_DAU": out["A3"]["critique_cpu"],
             "critique_cpu_SR15_DA": round(sum(r.get("critique_cpu", 0) for r in sr15.values()), 1),
             "queries_DBU": sum(c["queries"] for c in crit), "queries_DAU": sum(c["queries"] for r in dau.values() for c in r.get("critique") or []),
             "learn_cpu_DBU": round(sum(r["cpu"] for r in dbu.values()), 1)}

# ---------------------------------------------------------------- C
arms = {}
for arm in ("DFU", "DBFU", "DRFU"):
    res, _ = table(arm)
    o = outcomes(res)
    cr = [c for r in res.values() for c in (r.get("critique") or [])]
    arms[arm] = {"totals": dict(Counter(o.values())), "wrong": sum(v == "WRONG" for v in o.values()), "verified": sum(v == "VERIFIED" for v in o.values()),
                 "wrong_list": sorted(k for k, v in o.items() if v == "WRONG"), "refutations": sum(c["refuted"] for c in cr),
                 "queries": sum(c["queries"] for c in cr), "learn_cpu": round(sum(r["cpu"] for r in res.values()), 1)}
c0, c1, c2 = arms["DFU"]["wrong"], arms["DBFU"]["wrong"], arms["DRFU"]["wrong"]
out["C"] = arms | {"C1": None if c0 == 0 else (c1 < c0 and c1 <= c2), "C2": arms["DBFU"]["verified"] >= arms["DFU"]["verified"]}

# ---------------------------------------------------------------- G
names = [f for _, f in S7.PAIRS] + [f for _, f in S7.MAN["disqualified"]]
hits = [n for n in names if re.search(r"\b" + re.escape(n) + r"\b", open("l3s16_axiom.py").read())]
frozen = "/home/claude/neumann/deploy/neumann_worker_sr12"
fh = {fn: hashlib.sha256(open(os.path.join(frozen, fn), "rb").read()).hexdigest() for fn in sorted(os.listdir(frozen)) if fn.endswith(".py")}
out["G"] = {"family_names": hits, "frozen_hash_ok": hashlib.sha256(json.dumps(fh, sort_keys=True).encode()).hexdigest() == "0b829406865827e89047a6d958ed501c7f2916b686dcc8cddc6f1040ca6972aa"}
json.dump({"offline_rows": rows}, open(f"{OUT}/offline.json", "w"), indent=1, default=str)
json.dump(out, open(f"{OUT}/summary.json", "w"), indent=1, default=str, ensure_ascii=False)
print(json.dumps(out, indent=1, default=str, ensure_ascii=False))
