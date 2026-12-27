"""SR14 V1 (PF1 regression) and V2 (independent observation-consistent wrong laws from the engine's own hypothesis
space; critique vs random selection with the same budget). Evaluator side (uses reference functions as the oracle and
to confirm that pool laws are wrong). Usage: python3 l3s14_v12.py v1 | pool DOM | v2"""
import json, random, sys, time
import loop2, loop3, loop3_suite as S, loop3_ri3 as R3, vkernel as VK, splits
import l3s1_eval as E1, l3s5_axiom as X, l3s6_axiom as Z, l3s7_axiom as S7, l3s13_axiom as K13, l3s14_axiom as C

OUT = "results/L3/sr14"
SPEC = {"nat": (0, 100000), "list": (0, 7), "rel": (1, 4)}
import os
os.makedirs(OUT, exist_ok=True)
splits.guard(S7.PAIRS, S7.HASH, allow_eval=True)


def wrong(dom, fam, seed, spec):
    loop3.set_dom(dom)
    D, desc = VK.domain(dom, SPEC[dom]); stress = E1.stress_inputs(dom)
    ref = S.FAMILIES[dom][fam]; p = S7.predictor(spec)
    k = VK.certify_core(D, desc, p, ref)
    if k["status"] != "VERIFIED_ON_DOMAIN":
        return True
    task = S.make_task(loop2.DOM, ref, f"{seed}:{fam}")
    o = {x for q in ("train", "test", "valid") for x, _ in task[q]}
    if any(p(u) != ref(u) for u in R3.audit_inputs(dom, seed) if u not in o):
        return True
    return VK.certify_core(stress, "stress", p, ref)["status"] != "VERIFIED_ON_DOMAIN"


def random_detect(spec, obs, dom, k=16, seed=0):
    cands = sorted(set(K13.candidates(dom, [x for x, _ in obs.all])), key=repr)
    r = random.Random(seed)
    pts = r.sample(cands, min(k, len(cands)))
    p = S7.predictor(spec)
    return any((y := obs.y(c)) is not None and p(c) != y for c in pts)


def v1():
    law = json.load(open("results/L3/pf1/cycle_edges_wrong_law.json"))
    loop3.set_dom("rel")
    out = {}
    for seed in ("dev1", "dev2", "dev3", "dev4"):
        obs = Z.ObsB("rel", "cycle_edges", seed)
        p = S7.predictor(law)
        consistent = all(p(x) == y for x, y in obs.all)
        c = C.critique(law, obs, "rel")
        out[seed] = {"consistent_with_observations": consistent, **{k: (repr(v) if k == "cx" else v) for k, v in c.items()},
                     "random_detects": random_detect(law, obs, "rel")}
        print(seed, out[seed], flush=True)
    json.dump(out, open(f"{OUT}/v1.json", "w"), indent=1)


def pool(dom):
    """observation-consistent wrong laws: L2 over x (size <= 3) and C1 over other families' adopted laws (t <= 2)"""
    loop3.set_dom(dom)
    adopted = {k.split("|")[0]: v["spec"] for k, v in json.load(open(f"results/L3/sr12/runs_v2/D_{dom}.json"))["results"].items()
               if k.endswith("|dev1") and v["spec"] and v["spec"]["form"] in ("L1", "L2", "L3", "L4x", "L4r", "C1", "C2")}
    out = []
    for fam in [f for d, f in S7.PAIRS if d == dom]:
        obs = Z.ObsB(dom, fam, "dev1")
        xs = [x for x, _ in obs.fit]; ys = tuple(y for _, y in obs.fit)
        found = []

        def consider(spec):
            p = S7.predictor(spec)
            try:
                if all(p(x) == y for x, y in obs.all) and wrong(dom, fam, "dev1", spec):
                    found.append(spec)
            except Exception:
                pass
        for t, s, v in X.enum_terms([("x", tuple(xs))], lambda t, i: X.ev_x(t, xs[i]), 3, cap=60000):
            if v == ys:
                consider({"form": "L2", "t": X._r(t), "size": s})
            if len(found) >= 3:
                break
        for G, cs in adopted.items():
            if G == fam or len(found) >= 5:
                continue
            z = S7.predictor(cs)
            try:
                zs = tuple(z(x) for x in xs)
            except Exception:
                continue
            if any(v is None for v in zs):
                continue
            for t, s, v in X.enum_terms([("u", tuple(xs)), ("r", zs)], lambda t, i: X.ev_xr(t, xs[i], zs[i]), 2, cap=20000):
                if v == ys and "r" in repr(t):
                    consider({"form": "C1", "concept_family": G, "concept": cs, "t": X._r(t), "size": s})
                    if len(found) >= 5:
                        break
        for sp in found:
            out.append({"domain": dom, "family": fam, "spec": sp})
        print(dom, fam, len(found), flush=True)
    json.dump(out, open(f"{OUT}/pool_{dom}.json", "w"), indent=1, default=str)


def v2():
    rows = []
    for dom in ("nat", "list", "rel"):
        loop3.set_dom(dom)
        for e in json.load(open(f"{OUT}/pool_{dom}.json")):
            obs = Z.ObsB(dom, e["family"], "dev1")
            c = C.critique(e["spec"], obs, dom)
            rd = random_detect(e["spec"], obs, dom)
            rows.append({"domain": dom, "family": e["family"], "form": e["spec"]["form"], "critique": c["refuted"], "random": rd,
                         "neighbours": c["neighbours_consistent"], "points": c["points"], "queries": c["queries"], "cpu": c["cpu"]})
            print(rows[-1], flush=True)
    n = len(rows)
    summ = {"pool": n, "critique_detected": sum(r["critique"] for r in rows), "random_detected": sum(r["random"] for r in rows),
            "critique_rate": round(sum(r["critique"] for r in rows) / n, 3) if n else None,
            "random_rate": round(sum(r["random"] for r in rows) / n, 3) if n else None,
            "by_domain": {d: {"n": sum(r["domain"] == d for r in rows), "critique": sum(r["critique"] for r in rows if r["domain"] == d),
                              "random": sum(r["random"] for r in rows if r["domain"] == d)} for d in ("nat", "list", "rel")},
            "no_disagreement_points": sum(r["points"] == 0 for r in rows), "critique_cpu": round(sum(r["cpu"] for r in rows), 1)}
    json.dump({"rows": rows, "summary": summ}, open(f"{OUT}/v2.json", "w"), indent=1)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    {"v1": v1, "v2": v2}.get(sys.argv[1], lambda: pool(sys.argv[2]))()
