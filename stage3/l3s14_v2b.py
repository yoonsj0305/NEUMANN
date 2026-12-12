"""SR14 V2 supplement (post-hoc, outside the gates; recorded because the pre-registered V2 pool was empty).
Same hypothesis space and per-family cap as V2, but the observation view is the 48 fit points only: wrong laws that
the fit points could not exclude. Critique and random selection both see only that view (neighbours are filtered on it).
Also counts, per family, how many fit-consistent candidates the full observation set eliminates.
Usage: python3 l3s14_v2b.py pool DOM | eval"""
import json, sys
import loop3, l3s5_axiom as X, l3s6_axiom as Z, l3s7_axiom as S7, l3s14_axiom as C
import l3s14_v12 as V

OUT = V.OUT


class FitView:
    def __init__(self, base):
        self.base, self.fit, self.all = base, base.fit, list(base.fit)

    @property
    def queries(self):
        return self.base.queries

    def y(self, v):
        return self.base.y(v)


def pool(dom):
    loop3.set_dom(dom)
    adopted = {k.split("|")[0]: v["spec"] for k, v in json.load(open(f"results/L3/sr12/runs_v2/D_{dom}.json"))["results"].items()
               if k.endswith("|dev1") and v["spec"] and v["spec"]["form"] in ("L1", "L2", "L3", "L4x", "L4r", "C1", "C2")}
    out, stats = [], {}
    for fam in [f for d, f in S7.PAIRS if d == dom]:
        obs = Z.ObsB(dom, fam, "dev1")
        xs = [x for x, _ in obs.fit]; ys = tuple(y for _, y in obs.fit)
        st = {"fit_consistent": 0, "obs_consistent": 0, "wrong_fit_only": 0}
        found = []

        def consider(spec):
            st["fit_consistent"] += 1
            p = S7.predictor(spec)
            try:
                if all(p(x) == y for x, y in obs.all):
                    st["obs_consistent"] += 1
                    return
                if len(found) < 5 and V.wrong(dom, fam, "dev1", spec):
                    found.append(spec); st["wrong_fit_only"] += 1
            except Exception:
                pass
        for t, s, v in X.enum_terms([("x", tuple(xs))], lambda t, i: X.ev_x(t, xs[i]), 3, cap=60000):
            if v == ys:
                consider({"form": "L2", "t": X._r(t), "size": s})
        for G, cs in adopted.items():
            if G == fam:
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
        out += [{"domain": dom, "family": fam, "spec": sp} for sp in found]
        stats[fam] = st
        print(dom, fam, st, flush=True)
    json.dump({"pool": out, "stats": stats}, open(f"{OUT}/pool_fit_{dom}.json", "w"), indent=1, default=str)


def evaluate():
    rows, stats = [], {}
    for dom in ("nat", "list", "rel"):
        loop3.set_dom(dom)
        d = json.load(open(f"{OUT}/pool_fit_{dom}.json"))
        stats[dom] = {k: sum(s[k] for s in d["stats"].values()) for k in ("fit_consistent", "obs_consistent", "wrong_fit_only")}
        for e in d["pool"]:
            view = FitView(Z.ObsB(dom, e["family"], "dev1"))
            c = C.critique(e["spec"], view, dom)
            rd = V.random_detect(e["spec"], view, dom)
            rows.append({"domain": dom, "family": e["family"], "form": e["spec"]["form"], "critique": c["refuted"], "random": rd,
                         "neighbours": c["neighbours_consistent"], "points": c["points"], "queries": c["queries"], "cpu": c["cpu"]})
            print(rows[-1], flush=True)
    n = len(rows)
    summ = {"pool": n, "enumeration": stats,
            "critique_detected": sum(r["critique"] for r in rows), "random_detected": sum(r["random"] for r in rows),
            "critique_rate": round(sum(r["critique"] for r in rows) / n, 3) if n else None,
            "random_rate": round(sum(r["random"] for r in rows) / n, 3) if n else None,
            "both": sum(r["critique"] and r["random"] for r in rows),
            "critique_only": sum(r["critique"] and not r["random"] for r in rows),
            "random_only": sum(r["random"] and not r["critique"] for r in rows),
            "by_domain": {d: {"n": sum(r["domain"] == d for r in rows), "critique": sum(r["critique"] for r in rows if r["domain"] == d),
                              "random": sum(r["random"] for r in rows if r["domain"] == d)} for d in ("nat", "list", "rel")},
            "by_form": {f: {"n": sum(r["form"] == f for r in rows), "critique": sum(r["critique"] for r in rows if r["form"] == f),
                            "random": sum(r["random"] for r in rows if r["form"] == f)} for f in ("L2", "C1")},
            "no_disagreement_points": sum(r["points"] == 0 for r in rows), "critique_cpu": round(sum(r["cpu"] for r in rows), 1)}
    json.dump({"rows": rows, "summary": summ}, open(f"{OUT}/v2b.json", "w"), indent=1)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    evaluate() if sys.argv[1] == "eval" else pool(sys.argv[2])
