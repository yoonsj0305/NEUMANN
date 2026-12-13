"""L3-SR14 (contract results/L3/L3_SR14_CONTRACT.md, b3e4fcc7): self-critical axiomatization.
A law is criticised through its observation-consistent structural neighbours: generic edits of every subterm built
only from the substrate's operator tables; the neighbours that still reproduce every observation are the structures
the observations could not tell apart. The inputs where the law and those neighbours disagree are where it can break;
the K most disagreed candidates (worker generator beyond the observed scale) are queried. Refutation needs an oracle
mismatch, so a correct law is never refuted."""
import time
import loop2
import l3s5_axiom as X, l3s7_axiom as S7, l3s13_axiom as K13

K, MAX_NEIGHBOURS = 16, 400
FIELDS = {"L2": (["t"], ["x"]), "L4x": (list("abpq"), ["x"]), "L3": (["t"], ["u", "r"]), "L4r": (list("abpq"), ["u", "r"]),
          "C1": (["t"], ["u", "r"]), "C2": (["t"], ["u", "r"]), "K2": (["t"], ["u", "r"]), "K4": (list("abpq"), ["u", "r"])}


def _sub(t, path=()):
    yield path, t
    if isinstance(t, tuple):
        for i, c in enumerate(t[1:], 1):
            yield from _sub(c, path + (i,))


def _rep(t, path, new):
    if not path:
        return new
    l = list(t); l[path[0]] = _rep(t[path[0]], path[1:], new); return tuple(l)


def edits(t, leaves):
    out = []
    for path, s in _sub(t):
        for u in loop2.UNARY:
            out.append(_rep(t, path, (u, s)))
        for b in loop2.BINARY:
            for lf in leaves:
                out += [_rep(t, path, (b, s, lf)), _rep(t, path, (b, lf, s))]
            out.append(_rep(t, path, (b, s, s)))
        if isinstance(s, tuple):
            out += [_rep(t, path, c) for c in s[1:]]
            if len(s) == 3:
                out.append(_rep(t, path, (s[0], s[2], s[1])))
    seen, res = {t}, []
    for e in out:
        if e not in seen:
            seen.add(e); res.append(e)
    return res


NEIGHBOUR_CALLS = [0]          # AR2 G7 instrumentation


def neighbours(spec):
    NEIGHBOUR_CALLS[0] += 1
    f = spec["form"]
    if f == "L1":
        fields, leaves = None, ["x", "y"]
        out = []
        for i, a in enumerate(spec["axioms"]):
            for e in edits(X._lit(a), leaves):
                sp = dict(spec); ax = list(spec["axioms"]); ax[i] = repr(e); sp["axioms"] = ax; out.append(sp)
        return out
    if f not in FIELDS:
        return []
    fields, leaves = FIELDS[f]
    out = []
    for k in fields:
        for e in edits(X._lit(spec[k]), leaves):
            sp = dict(spec); sp[k] = X._r(e); out.append(sp)
    return out


def critique(spec, obs, dom, k=K):
    t0 = time.process_time()
    pred = S7.predictor(spec)
    cons = []
    for sp in neighbours(spec)[:MAX_NEIGHBOURS]:
        try:
            p = S7.predictor(sp)
            if all(p(x) == y for x, y in obs.all):
                cons.append(p)
        except Exception:
            continue
    cands = sorted(set(K13.candidates(dom, [x for x, _ in obs.all])), key=repr)
    scored = []
    for c in cands:
        try:
            v = pred(c)
            n = sum(1 for p in cons if p(c) != v)
        except Exception:
            continue
        if n:
            scored.append((-n, repr(c), c))
    scored.sort()
    pts = [c for _, _, c in scored[:k]]
    q0 = obs.queries; cx = None
    for c in pts:
        y = obs.y(c)
        if y is None:
            continue
        if pred(c) != y:
            cx = c; break
    return {"refuted": cx is not None, "cx": cx, "neighbours_consistent": len(cons), "points": len(pts),
            "queries": obs.queries - q0, "max_scale": max((K13.scale(c) for c in pts), default=None),
            "cpu": round(time.process_time() - t0, 3)}


def unit(spec, obs, crit, stage, concept_units, defined_scope):
    """minimal knowledge unit (DECISIONS 2026-12-12 16:27)"""
    premise = []
    if spec.get("form") == "C1":
        cf = spec.get("concept_family")
        premise.append({"concept": cf, "concept_certified_scope": (concept_units.get(cf) or {}).get("certified_scope")})
    return {"law": spec, "derivation": {"form": spec.get("form"), "stage": stage},
            "premise": premise,
            "defined_scope": {"proven_defined_up_to": defined_scope} if defined_scope else {"guarantee": "none"},
            "certified_scope": {"checked_inputs": len(obs.all) + (crit or {}).get("points", 0),
                                "observed_inputs": len(obs.all), "critique_points": (crit or {}).get("points", 0),
                                "max_scale_checked": max([K13.scale(x) for x, _ in obs.all] + ([crit["max_scale"]] if crit and crit.get("max_scale") is not None else [])),
                                "claim": "correct on the checked inputs only; no claim beyond them"},
            "evidence": {"observations": len(obs.all), "critique_queries": (crit or {}).get("queries", 0),
                         "counterexample": repr(crit["cx"]) if crit and crit.get("cx") is not None else None}}
