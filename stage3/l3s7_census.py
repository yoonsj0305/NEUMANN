"""SR7 step 0 (directive 2026-12-11 11:48: "기존 기질로 구성할 수 있는지 먼저 시험"): which input-property-dependent
concepts can the existing substrate build, found without naming the property?
For every term c(x) (size <= 4, de-duplicated on a probe) its invariance profile is measured on observed dev inputs:
  G_c = { g in substrate unary ops : c(g(u)) == c(u) for every probe u where g(u) is defined }.
Classes: constant (one value on all probes), orbit-invariant (G_c = all ops, not constant), partial (G_c a proper
non-empty subset, not constant). The evaluator-side label of what property an orbit-invariant depends on is computed
afterwards and is not used by the census. With --ablate OP the op is removed from the substrate first.
Usage: python3 l3s7_census.py dom out.json [--ablate OP]"""
import json, sys, time
import loop2, loop3, l3_learn as L, l3s5_axiom as X, l3s6_axiom as Z


def census(dom, ablate=None, k=4, nprobe=24):
    loop3.set_dom(dom)
    if ablate:
        loop2.UNARY.pop(ablate, None); loop2.BINARY.pop(ablate, None)
    fams = [f for d, f in Z.DEV if d == dom]
    obs = Z.ObsB(dom, fams[0], "dev1")
    P = [x for x, _ in obs.all][:nprobe] + obs.boundary[:8]
    ops = dict(loop2.UNARY)
    out = {"constant": [], "orbit_invariant": [], "partial": []}
    n = 0
    for t, s, v in X.enum_terms([("x", tuple(P))], lambda t, i: X.ev_x(t, P[i]), k, cap=60000):
        n += 1
        if any(a is None for a in v):
            continue
        if all(a == v[0] for a in v):
            out["constant"].append({"term": X._r(t), "size": s}); continue
        G = []
        for gname, g in ops.items():
            ok = True
            for u, cu in zip(P, v):
                try:
                    w = g(u)
                except Exception:
                    w = None
                if w is None or loop2.DOM["big"](w):
                    continue
                if X.ev_x(t, w) != cu:
                    ok = False; break
            if ok:
                G.append(gname)
        if len(G) == len(ops):
            out["orbit_invariant"].append({"term": X._r(t), "size": s})
        elif G and t != "x":
            out["partial"].append({"term": X._r(t), "size": s, "invariant_under": G})
    return {"domain": dom, "ablate": ablate, "terms_enumerated": n, "n_probe": len(P),
            "counts": {c: len(v) for c, v in out.items()},
            "constant": out["constant"][:20], "orbit_invariant": out["orbit_invariant"][:40],
            "partial_profiles": _profiles(out["partial"])}


def _profiles(partial):
    prof = {}
    for p in partial:
        key = ",".join(p["invariant_under"])
        prof.setdefault(key, []).append(p["term"])
    return {k: {"n": len(v), "smallest": sorted(v, key=len)[:5]} for k, v in sorted(prof.items(), key=lambda kv: -len(kv[1]))}


if __name__ == "__main__":
    dom, out = sys.argv[1], sys.argv[2]
    ab = sys.argv[sys.argv.index("--ablate") + 1] if "--ablate" in sys.argv else None
    t0 = time.process_time()
    r = census(dom, ab)
    r["cpu"] = round(time.process_time() - t0, 1)
    json.dump(r, open(out, "w"), indent=1)
    print(json.dumps({k: r[k] for k in ("domain", "ablate", "counts", "cpu")}), r["orbit_invariant"][:6])
