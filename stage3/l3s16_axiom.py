"""L3-SR16 (contract results/L3/L3_SR16_CONTRACT.md): standard-first self-criticism and the random-query control.
Standard boundary check: 16 inputs at equal spacing over the SR15 input pool (below and beyond the observed scale)
sorted by scale; inputs already labelled are not queried again (shared evidence). Competitor analysis (SR15) runs only
when the check passed and the law uses a premise beyond the premise's certified scale. Refutation rule = SR15."""
import random, time
import l3s7_axiom as S7, l3s13_axiom as K13, l3s15_axiom as C15

K = 16


def pool_of(obs, dom):
    xs = [x for x, _ in obs.all]
    hi = sorted(set(K13.candidates(dom, xs)), key=repr)
    lo = sorted(set(C15.low(dom)) - set(xs), key=repr)
    return lo + hi, max(K13.scale(x) for x in xs), max(K13.scale(c) for c in hi)


def even(pool, n):
    s = sorted(pool, key=lambda c: (K13.scale(c), repr(c)))
    if n >= len(s):
        return s
    return [s[round(i * (len(s) - 1) / (n - 1))] for i in range(n)]


def _check(pred, obs, pts, m_obs):
    q0, limits = obs.queries, []
    for c in pts:
        y = obs.y(c)
        if y is None:
            continue
        v = C15._safe(pred, c)
        if v is None:
            if C15._big(y):
                continue
            if K13.scale(c) <= m_obs:
                return c, obs.queries - q0, limits
            limits.append(repr(c)[:80]); continue
        if v != y:
            return c, obs.queries - q0, limits
    return None, obs.queries - q0, limits


def _out(cx, n, q, pts, state, t0):
    return {"refuted": cx is not None, "cx": cx, "points": n, "queries": q, "neighbours_consistent": 0,
            "max_scale": max((K13.scale(c) for c in pts), default=None), "state": state, "cpu": round(time.process_time() - t0, 3)}


def critique_std(spec, obs, dom, units=None):
    t0 = time.process_time()
    pool, m_obs, top = pool_of(obs, dom)
    pts = even(pool, K)
    pred = S7.predictor(spec)
    cx, q, limits = _check(pred, obs, pts, m_obs)
    state = {"standard_points": len(pts), "defined_scope_limits": limits}
    if cx is not None:
        return _out(cx, len(pts), q, pts, state | {"state": "refuted by standard boundary check"}, t0)
    if not C15.premise_beyond(spec, units, top):
        return _out(None, len(pts), q, pts, state | {"state": "standard boundary check passed; competitor analysis not needed"}, t0)
    c = C15.critique(spec, obs, dom, units)
    c["points"] += len(pts); c["queries"] += q
    c["state"] = state | {"state": "competitor analysis: " + c["state"]["state"], "competitor": c["state"]}
    c["cpu"] = round(time.process_time() - t0, 3)
    return c


def critique_rand(spec, obs, dom, units=None):
    t0 = time.process_time()
    pool, m_obs, _ = pool_of(obs, dom)
    pts = random.Random(0).sample(pool, min(K, len(pool)))
    cx, q, limits = _check(S7.predictor(spec), obs, pts, m_obs)
    return _out(cx, len(pts), q, pts, {"state": "random check " + ("refuted" if cx is not None else "passed"),
                                       "defined_scope_limits": limits}, t0)
