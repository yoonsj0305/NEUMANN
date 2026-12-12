"""L3-SR15: adaptive self-criticism (directive 2026-12-12 17:30).
One principle: a distinguishing experiment is an input where the law's prediction can differ from the truth, read off
the law itself: (a) observation-consistent structural competitors (SR14 neighbours) disagree with it, or (b) the law
cannot compute a value inside the scale it already claims. Inputs come from one pool over all scales (substrate
generator below and beyond the observed scale). Computation is spent only where it can find such an input:
  1. competitors are screened on the fit points first (cheap early exit);
  2. the law and the screened competitors are evaluated on a budget of B pool inputs; no disagreement and no
     undefinedness there -> stop: "no distinguishing experiment within budget", certified scope unchanged (no claim);
  3. otherwise full observation consistency is checked only for competitors that disagreed, then the whole pool is
     scored and the K most disagreed inputs are queried;
  4. a law whose premise is used beyond the premise's certified scale gets a stricter budget (miss 0.01 vs 0.05).
Competitors of a law y = t(x, z(x)) (C1, C2) share the premise z, so z is evaluated once per input.
Refutation needs an oracle answer the law contradicts; a law undefined beyond its observed scale where the truth is
representable narrows its defined scope instead (SR13: no guarantee, not refuted)."""
import math, random, time
import loop2
import l3s5_axiom as X, l3s7_axiom as S7, l3s13_axiom as K13, l3s14_axiom as C14

K, NLOW, RATE = 16, 200, 22 / 400
B_HIGH = math.ceil(math.log(0.05) / math.log(1 - RATE))          # 53: P(no distinguishing input) <= 0.05 at the PF1 rate
B_HIGH_PRIORITY = math.ceil(math.log(0.01) / math.log(1 - RATE)) # 82: the same rule at 0.01 for premises beyond scope
B_LOW = 16


def low(dom, seed=15):
    r = random.Random(seed); out = []
    for k in range(NLOW):
        if dom == "rel":
            m = r.randrange(1, 4); p = [0, 1 / m, 0.5, 1.0][k % 4]
            out.append((m, sum(1 << (i * m + j) for i in range(m) for j in range(m) if r.random() < p)))
        elif dom == "list":
            pp = [0, .5, .9][k % 3]; a = []
            for _ in range(r.randrange(0, 4)):
                a.append(a[-1] if a and r.random() < pp else r.randrange(4))
            out.append(tuple(a))
        else:
            out.append(r.randrange(0, 65))
    return out


def _safe(p, x):
    try:
        return p(x)
    except Exception:
        return None


def _big(v):
    try:
        return v is not None and loop2.DOM["big"](v)
    except Exception:
        return False


def _builder(spec):
    """predictor builder; for y = t(x, z(x)) the premise z is shared by the law and its competitors"""
    if spec.get("form") not in ("C1", "C2"):
        return S7.predictor
    z, memo = S7.predictor(dict(spec, t="r")), {}          # t = r: the premise itself
    def zc(x):
        if x not in memo:
            memo[x] = _safe(z, x)
        return memo[x]
    def build(sp):
        t = X._lit(sp["t"])
        return lambda x: (lambda v: None if v is None else X.ev_xr(t, x, v))(zc(x))
    return build


def premise_beyond(spec, units, top):
    if spec.get("form") != "C1":
        return False
    u = (units or {}).get(spec.get("concept_family"))
    if not u:
        return True
    return u["certified_scope"]["max_scale_checked"] < top


def critique(spec, obs, dom, units=None, k=K):
    t0 = time.process_time()
    xs = [x for x, _ in obs.all]
    m_obs = max(K13.scale(x) for x in xs)
    hi = sorted(set(K13.candidates(dom, xs)), key=repr)
    lo = sorted(set(low(dom)) - set(xs), key=repr)
    pool = lo + hi
    top = max(K13.scale(c) for c in hi)
    priority = premise_beyond(spec, units, top)
    r = random.Random(15)
    batch = r.sample(lo, min(B_LOW, len(lo))) + r.sample(hi, min(B_HIGH_PRIORITY if priority else B_HIGH, len(hi)))
    build = _builder(spec)
    pred = build(spec)
    comp = []
    for sp in C14.neighbours(spec)[:C14.MAX_NEIGHBOURS]:
        try:
            p = build(sp)
        except Exception:
            continue
        if all(_safe(p, x) == y for x, y in obs.fit):
            comp.append(p)
    lv = {c: _safe(pred, c) for c in batch}
    undef = [c for c in batch if lv[c] is None and K13.scale(c) <= m_obs]
    dis = [p for p in comp if any(_safe(p, c) != lv[c] for c in batch)]
    state = {"priority": priority, "budget": len(batch), "competitors_fit": len(comp), "competitors_disagreeing": len(dis)}
    if not dis and not undef:
        return _out(None, [], obs, state | {"state": "no distinguishing experiment within budget"}, t0, 0)
    q0 = obs.queries
    dis = [p for p in dis if all(_safe(p, x) == y for x, y in obs.all)]
    state["competitors_consistent"] = len(dis)
    scored = []
    if dis:
        for c in pool:
            v = lv[c] if c in lv else _safe(pred, c)
            n = sum(1 for p in dis if _safe(p, c) != v)
            if n:
                scored.append((-n, K13.scale(c), repr(c), c))
    scored.sort()
    pts = undef[:k // 2] if undef else []
    pts += [c for *_, c in scored if c not in pts][:k - len(pts)]
    if not pts:
        return _out(None, [], obs, state | {"state": "no distinguishing experiment within budget"}, t0, 0)
    cx, limits = None, []
    for c in pts:
        y = obs.y(c)
        if y is None:
            continue
        v = _safe(pred, c)
        if v is None:
            if _big(y):
                continue
            if K13.scale(c) <= m_obs:
                cx = c; break
            limits.append(c); continue
        if v != y:
            cx = c; break
    state["state"] = "refuted" if cx is not None else "tested, no counterexample"
    state["defined_scope_limits"] = [repr(c)[:80] for c in limits]
    return _out(cx, pts, obs, state, t0, obs.queries - q0)


def _out(cx, pts, obs, state, t0, q):
    return {"refuted": cx is not None, "cx": cx, "points": len(pts), "queries": q,
            "max_scale": max((K13.scale(c) for c in pts), default=None),
            "neighbours_consistent": state.get("competitors_consistent", 0), "state": state,
            "cpu": round(time.process_time() - t0, 3)}
