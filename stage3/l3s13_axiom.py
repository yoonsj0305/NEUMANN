"""L3-SR13 (contract results/L3/L3_SR13_CONTRACT.md, 4619df46): depth-frontier points. A law is a finite term, so it
can only part from the target where the substrate's own iteration runs deeper than anything observed. The worker
generates candidates beyond the observed scale with its own generator, measures their iteration depth, and offers the
deepest ones (beyond the observed maximum) as observations every law must reproduce."""
import random
import loop2

K, NCAND, CAP = 16, 400, 64


def scale(x):
    if isinstance(x, int):
        return x
    if isinstance(x, tuple) and len(x) == 2 and loop2.DOM.get("name") == "rel":
        return x[0]
    return len(x)


def depth(x):
    best = 0
    for h in loop2.UNARY.values():
        best = max(best, _iter(lambda v: h(v), x))
    for b in loop2.BINARY.values():
        best = max(best, _iter(lambda v: b(v, x), x))
    return best


def _iter(step, x):
    v, seen = x, {x}
    for k in range(1, CAP + 1):
        try:
            w = step(v)
        except Exception:
            return 0
        if w is None or loop2.DOM["big"](w):
            return 0
        if w == v or w in seen:
            return k
        seen.add(w); v = w
    return 0                      # did not settle within the cap: not used


def candidates(dom, xs, seed=13):
    r = random.Random(seed)
    m = max(scale(x) for x in xs)
    out = []
    for k in range(NCAND):
        if dom == "rel":
            n = r.randrange(m + 1, 2 * m + 1)
            p = [1 / n, 1.5 / n, 2 / n, 0.25][k % 4]
            out.append((n, sum(1 << (i * n + j) for i in range(n) for j in range(n) if r.random() < p)))
        elif dom == "list":
            p = [0, .3, .6, .9][k % 4]; a = []
            for _ in range(r.randrange(m + 1, 2 * m + 1)):
                a.append(a[-1] if a and r.random() < p else r.randrange(4))
            out.append(tuple(a))
        else:
            lo, hi = m + 1, max(m + 2, m * m)
            out.append(int(lo * (hi / lo) ** r.random()))
    return out


def frontier(dom, xs):
    """deepest candidates beyond the observed maximum depth; returns (points, scope)"""
    d_obs = max(depth(x) for x in xs)
    cand = sorted(((depth(c), repr(c), c) for c in set(candidates(dom, xs))), key=lambda t: (-t[0], t[1]))
    pts = [c for d, _, c in cand if d > d_obs][:K]
    scope = {"observed_max_scale": max(scale(x) for x in xs), "observed_max_depth": d_obs,
             "frontier_max_scale": max((scale(p) for p in pts), default=None),
             "frontier_max_depth": max((depth(p) for p in pts), default=None), "frontier_points": len(pts)}
    return pts, scope
