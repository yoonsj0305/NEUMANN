"""SR15 evaluator (contract results/L3/L3_SR15_CONTRACT.md).
Part 1 (offline selectors): A (SR15), S14, R16, T16 and equal-CPU R / T on the independent pools and regressions.
Part 2 (integrated): DA (G1, G5, G6), U1+W+A (G2), U1+G(+A), G7. Usage: python3 l3s15_eval.py [offline|integrated|all]"""
import glob, json, os, random, re, sys, time
from collections import Counter
import loop2, loop3, l3s6_axiom as Z, l3s7_axiom as S7, l3s13_axiom as K13
import l3s14_axiom as C14, l3s15_axiom as C15, l3s15_judge as J

OUT = "results/L3/sr15"


class FitView:
    def __init__(self, base):
        self.base, self.fit, self.all = base, base.fit, list(base.fit)

    @property
    def queries(self):
        return self.base.queries

    def y(self, v):
        return self.base.y(v)


def pool_of(obs, dom):
    xs = [x for x, _ in obs.all]
    hi = sorted(set(K13.candidates(dom, xs)), key=repr)
    lo = sorted(set(C15.low(dom)) - set(xs), key=repr)
    return lo + hi, max(K13.scale(x) for x in xs)


def contradicts(pred, c, y, m_obs):
    if y is None:
        return False
    v = C15._safe(pred, c)
    if v is None:
        return not C15._big(y) and K13.scale(c) <= m_obs
    return v != y


def baseline(spec, obs, dom, pts, m_obs):
    p = S7.predictor(spec)
    return any(contradicts(p, c, obs.y(c), m_obs) for c in pts)


def even(pool, n):
    s = sorted(pool, key=lambda c: (K13.scale(c), repr(c)))
    if n >= len(s):
        return s
    return [s[round(i * (len(s) - 1) / max(1, n - 1))] for i in range(n)]


def selectors(spec, obs, dom):
    pool, m_obs = pool_of(obs, dom)
    a = C15.critique(spec, obs, dom)
    s14 = C14.critique(spec, obs, dom)
    p = S7.predictor(spec)
    t0 = time.process_time()
    for c in pool:
        C15._safe(p, c)
    per = max((time.process_time() - t0) / len(pool), 1e-6)
    n_eq = min(len(pool), max(16, int(a["cpu"] / per)))
    r = random.Random(0)
    return {"A": a["refuted"], "A_state": a["state"]["state"], "A_cpu": a["cpu"], "A_queries": a["queries"],
            "S14": s14["refuted"], "S14_cpu": s14["cpu"],
            "R16": baseline(spec, obs, dom, r.sample(pool, 16), m_obs),
            "T16": baseline(spec, obs, dom, even(pool, 16), m_obs),
            "eqcpu_n": n_eq, "R_eqcpu": baseline(spec, obs, dom, random.Random(1).sample(pool, n_eq), m_obs),
            "T_eqcpu": baseline(spec, obs, dom, even(pool, n_eq), m_obs)}


def offline():
    sets = {}
    for dom in ("nat", "list", "rel"):
        d = json.load(open(f"{OUT}/pool_{dom}.json"))
        sets.setdefault("P1_obs", []).extend((dom, e["family"], "dev1", e["spec"], "obs", e["kind"]) for e in d["pool"])
        sets.setdefault("P1_fit", []).extend((dom, e["family"], "dev1", e["spec"], "fit", e["kind"]) for e in d["pool_fit"])
        if os.path.exists(f"{OUT}/aux_{dom}.json"):
            a = json.load(open(f"{OUT}/aux_{dom}.json"))
            sets.setdefault("P3_obs", []).extend((dom, e["family"], "dev1", e["spec"], "obs", e["spec"]["form"]) for e in a["pool"])
            sets.setdefault("P3_fit", []).extend((dom, e["family"], "dev1", e["spec"], "fit", e["spec"]["form"]) for e in a["pool_fit"])
    if os.path.exists(f"{OUT}/p2_wrong.json"):
        sets["P2"] = [(e["domain"], e["family"], e["seed"], e["spec"], "obs", "prior") for e in json.load(open(f"{OUT}/p2_wrong.json"))]
    law = json.load(open("results/L3/pf1/cycle_edges_wrong_law.json"))
    sets["REG_pf1"] = [("rel", "cycle_edges", s, law, "obs", "pf1") for s in ("dev1", "dev2", "dev3", "dev4")]
    sets["REG_mod3"] = [("nat", e["family"], "dev1", e["spec"], "fit", "mod3") for e in json.load(open("results/L3/sr14/pool_fit_nat.json"))["pool"]]
    rows = []
    for name, items in sets.items():
        for dom, fam, seed, spec, view, kind in items:
            loop3.set_dom(dom)
            base = Z.ObsB(dom, fam, seed)
            obs = base if view == "obs" else FitView(base)
            res = selectors(spec, obs, dom)
            rows.append({"set": name, "domain": dom, "family": fam, "seed": seed, "kind": kind, "form": spec["form"], **res})
            print(rows[-1], flush=True)
    summ = {}
    for name in sets:
        rr = [r for r in rows if r["set"] == name]
        summ[name] = {"n": len(rr), **{k: sum(r[k] for r in rr) for k in ("A", "S14", "R16", "T16", "R_eqcpu", "T_eqcpu")},
                      "A_cpu": round(sum(r["A_cpu"] for r in rr), 2), "S14_cpu": round(sum(r["S14_cpu"] for r in rr), 2),
                      "A_states": dict(Counter(r["A_state"] for r in rr))}
    indep = [r for r in rows if r["set"] in ("P1_obs", "P2", "P3_obs")]
    n = len(indep)
    summ["G3_union"] = {"n": n, **({k: round(sum(r[k] for r in indep) / n, 3) for k in ("A", "R16", "T16", "R_eqcpu", "T_eqcpu", "S14")} if n else {})}
    summ["G4"] = all(r["A"] for r in rows if r["set"] in ("REG_pf1", "REG_mod3"))
    json.dump({"rows": rows, "summary": summ}, open(f"{OUT}/offline.json", "w"), indent=1, default=str)
    print(json.dumps(summ, indent=1, ensure_ascii=False))


def integrated():
    base = {(r["domain"], r["family"], r["seed"]) for r in json.load(open("results/L3/sr8/evaluation.json")) if r["arm"] == "E" and r["outcome"] == "VERIFIED"}
    rows, sess, units, over, states = [], [], 0, [], Counter()
    for d in ("nat", "list", "rel"):
        f = json.load(open(f"{OUT}/runs/DA_{d}.json"))
        sess += list(f["session"].values())
        for k, r in f["results"].items():
            fam, seed = k.split("|")
            o = J.judge(d, fam, seed, r["spec"])
            crit = r.get("critique") or []
            rows.append({"domain": d, "family": fam, "seed": seed, "outcome": o, "status": r.get("status"), "form": r["spec"] and r["spec"]["form"],
                         "cpu": r["cpu"], "critique_cpu": r.get("critique_cpu", 0), "refutations": sum(c["refuted"] for c in crit),
                         "queries": sum(c["queries"] for c in crit)})
            for c in crit:
                states[(c.get("state") or {}).get("state")] += 1
            if r["spec"] is not None:
                u = r.get("unit")
                units += u is not None and "critique_state" in u
                if u:
                    cs = u["certified_scope"]
                    skipped = u.get("critique_state", {}).get("state") == "no distinguishing experiment within budget"
                    if (skipped and cs["checked_inputs"] != cs["observed_inputs"]) or "no claim beyond" not in cs["claim"]:
                        over.append(k)
    V = {(r["domain"], r["family"], r["seed"]) for r in rows if r["outcome"] == "VERIFIED"}
    refuted_correct = [(r["domain"], r["family"], r["seed"]) for r in rows if r["refutations"] and r["outcome"] == "VERIFIED"]
    pf = lambda tag: [p for d in ("nat", "list", "rel") for p in [f"results/L3/pf1/pf1_{d}_{tag}.json"] if os.path.exists(p)]

    def pf_sum(paths):
        if not paths:
            return None
        runs = [run for p in paths for run in json.load(open(p))["runs"]]
        rr = [x for run in runs for x in run["rows"]]
        return {"sessions": len(runs), "outcomes": dict(Counter(x["outcome"] for x in rr)), "uses_wrong": sum(x["uses_wrong"] for x in rr),
                "wrong_in": sum(r["wrong_in"] for r in runs), "denied": sum(r["denied"] for r in runs),
                "hash_ok": all(r["hash_before"] == r["hash_after"] for r in runs), "learn_cpu": round(sum(x["learn_cpu"] for x in rr), 1)}
    names = [f for _, f in S7.PAIRS] + [f for _, f in S7.MAN["disqualified"]]
    src = open("l3s15_axiom.py").read()
    hits = [n for n in names if re.search(r"\b" + re.escape(n) + r"\b", src)]
    body = src.split("def low(")[1].split("\ndef ", 1)[1]
    import hashlib
    frozen = "/home/claude/neumann/deploy/neumann_worker_sr12"
    fh = {fn: hashlib.sha256(open(os.path.join(frozen, fn), "rb").read()).hexdigest() for fn in sorted(os.listdir(frozen)) if fn.endswith(".py")}
    fhash = hashlib.sha256(json.dumps(fh, sort_keys=True).encode()).hexdigest()
    a_cpu = round(sum(r["critique_cpu"] for r in rows), 1)
    out = {"G1": {"verified": len(V), "base_kept": base <= V, "lost": sorted(base - V), "wrong": sum(r["outcome"] == "WRONG" for r in rows),
                  "totals": dict(Counter(r["outcome"] for r in rows)), "denied": sum(m["denied_access"] for m in sess),
                  "child_maxrss_mb": max((m.get("child_maxrss_mb") or 0) for m in sess)},
           "G2_U1WA": pf_sum(pf("sr15A")), "U1G": pf_sum(pf("sr15G")), "U1GA": pf_sum(pf("sr15GA")),
           "G5": {"critique_cpu_DA": a_cpu, "SR14_critique_cpu": 262.8, "reduction": round(1 - a_cpu / 262.8, 3), "target": 26.3,
                  "learn_cpu_DA": round(sum(r["cpu"] for r in rows), 1), "SR14_DX_learn": 897.5, "SR12_D_learn": 647.7,
                  "queries": sum(r["queries"] for r in rows),
                  "critique_cpu_by_form": {f: round(sum(r["critique_cpu"] for r in rows if r["form"] == f), 1) for f in sorted({r["form"] for r in rows if r["form"]})}},
           "G6": {"refuted_correct": refuted_correct, "adopted": len(V | {(r["domain"], r["family"], r["seed"]) for r in rows if r["outcome"] == "WRONG"}),
                  "with_critique_state": units, "scope_overclaims": over, "states": {str(k): v for k, v in states.items()}},
           "G7": {"family_names": hits, "domain_branch_outside_low": bool(re.search(r"\bdom\s*==", body)),
                  "frozen_sr12_hash": fhash, "frozen_expected": "0b829406865827e89047a6d958ed501c7f2916b686dcc8cddc6f1040ca6972aa"}}
    json.dump(rows, open(f"{OUT}/evaluation.json", "w"), indent=1, default=str)
    json.dump(out, open(f"{OUT}/integrated.json", "w"), indent=1, default=str, ensure_ascii=False)
    print(json.dumps(out, indent=1, default=str, ensure_ascii=False))


if __name__ == "__main__":
    w = sys.argv[1] if len(sys.argv) > 1 else "all"
    if w in ("offline", "all"):
        offline()
    if w in ("integrated", "all"):
        integrated()
