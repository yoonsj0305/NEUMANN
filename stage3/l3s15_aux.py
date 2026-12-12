"""SR15 auxiliary pool (directive: term-size enlargement is an auxiliary experiment). The engine's own hypothesis space
one size up from SR14 V2: L2 over x with size <= 4 and C1 over other families' adopted laws with t size <= 3, dev1.
obs pool: reproduces every observation and is wrong on the judge. fit pool: reproduces the 48 fit points and
contradicts a labelled observation (certainly wrong; used with the fit-only view). At most 3 per family each.
Usage: python3 l3s15_aux.py DOM"""
import json, sys
import loop3, l3s5_axiom as X, l3s6_axiom as Z, l3s7_axiom as S7, l3s15_judge as J

OUT = "results/L3/sr15"


def main(dom):
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (3 * 2 ** 30, 3 * 2 ** 30))
    loop3.set_dom(dom)
    res = json.load(open(f"results/L3/sr14/runs/DX_{dom}.json"))["results"]
    adopted = {k.split("|")[0]: v["spec"] for k, v in res.items()
               if k.endswith("|dev1") and v["spec"] and v["spec"]["form"] in ("L1", "L2", "L3", "L4x", "L4r", "C1", "C2")}
    pool, pool_fit, stats = [], [], {}
    for fam in sorted({k.split("|")[0] for k in res}):
        obs = Z.ObsB(dom, fam, "dev1")
        xs = [x for x, _ in obs.fit]; ys = tuple(y for _, y in obs.fit)
        st = {"fit_consistent": 0, "obs_consistent": 0, "obs_wrong": 0}
        keep, keep_fit = [], []

        def consider(spec):
            st["fit_consistent"] += 1
            try:
                p = S7.predictor(spec)
                ok = all(p(x) == y for x, y in obs.all)
            except Exception:
                return
            if not ok:
                if len(keep_fit) < 3:
                    keep_fit.append(spec)
                return
            st["obs_consistent"] += 1
            if len(keep) < 3 and J.judge(dom, fam, "dev1", spec) == "WRONG":
                st["obs_wrong"] += 1; keep.append(spec)
        try:
            for t, s, v in X.enum_terms([("x", tuple(xs))], lambda t, i: X.ev_x(t, xs[i]), 4, cap=60000):
                if v == ys and s >= 1:
                    consider({"form": "L2", "t": X._r(t), "size": s})
            for G, cs in adopted.items():
                if G == fam:
                    continue
                z = S7.predictor(cs)
                zs = tuple(z(x) for x in xs)
                if any(w is None for w in zs):
                    continue
                for t, s, v in X.enum_terms([("u", tuple(xs)), ("r", zs)], lambda t, i: X.ev_xr(t, xs[i], zs[i]), 3, cap=20000):
                    if v == ys and "r" in repr(t):
                        consider({"form": "C1", "concept_family": G, "concept": cs, "t": X._r(t), "size": s})
        except MemoryError:
            st["memory"] = True
        pool += [{"domain": dom, "family": fam, "spec": sp} for sp in keep]
        pool_fit += [{"domain": dom, "family": fam, "spec": sp} for sp in keep_fit]
        stats[fam] = st
        print(dom, fam, st, flush=True)
    json.dump({"pool": pool, "pool_fit": pool_fit, "stats": stats}, open(f"{OUT}/aux_{dom}.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main(sys.argv[1])
