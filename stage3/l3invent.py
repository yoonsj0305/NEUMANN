"""AR47: invention of a new execution structure when the representation runs out (contract results/L3/L3_AR47_CONTRACT.md).

What is given (declared, task-independent):
  - the existing representation: L2 terms over the base operations (loop2), relations C1(u, r) over a known quantity r;
  - one meta-principle: a quantity may be related to ITSELF at a smaller input. The task's own unknown function is
    treated as a quantity r = f(g(x)) for a decreasing measure g, exactly as a known concept is treated in C1.
What is invented (per task, from the task's observations only): the measure g, the relation h and the base value -
i.e. a new operation REC(g, h, c):  f(0) = c,  f(x) = h(x, f(g(x)))  (g(x) < x for x >= 1, g(0) = 0).
The new operation is a structure (pure data spec); once verified it is stored like any law and is reused by later tasks
through the existing C1 / LC machinery (no special path).

Discovery (relational, "self-relation"): pairs (x, f(x), f(g(x))) come from observations; missing f(g(x)) are asked
(counted queries). The relation h is then a version-space match over leaves (u, r) - the C1 fragment - not an
enumeration of whole programs. Standard synthesis (STD, the comparison arm) enumerates whole REC programs over the same
grammar and the same information (fit points, f(0)) with no self-relation step."""
import time
import l3s5_axiom as X, l3s7_axiom as S7

DEPTH = 64
G_SIZE, H_SIZE, M_PAIRS = 2, 3, 6
_G = None


def measures():
    """decreasing measures: L2 terms over x (size <= G_SIZE) with g(0) = 0 and g(x) < x on 1..256"""
    global _G
    if _G is None:
        out = []
        for t, s in S7.syntactic_terms(["x"], G_SIZE):
            if t == "x":
                continue
            try:
                if X.ev_x(t, 0) != 0 or any(not (isinstance(X.ev_x(t, x), int) and 0 <= X.ev_x(t, x) < x) for x in range(1, 257)):
                    continue
            except Exception:
                continue
            v = tuple(X.ev_x(t, x) for x in range(0, 300))
            if len(set(v)) < 3:
                continue                                    # a constant measure is no recursion
            if all(v != w for w, _, _ in out):
                out.append((v, t, s))
        _G = [(t, s) for _, t, s in out]
    return _G


def predictor(spec):
    g, h, c = X._lit(spec["g"]), X._lit(spec["h"]), spec["c"]

    def f(x):
        if not isinstance(x, int) or x < 0:
            return None
        chain, cur = [], x
        while cur > 0:
            try:
                n = X.ev_x(g, cur)
            except Exception:
                return None
            if n is None or not (0 <= n < cur) or len(chain) > DEPTH:
                return None
            chain.append(cur); cur = n
        v = c
        for u in reversed(chain):
            try:
                v = X.ev_xr(h, u, v)
            except Exception:
                return None
            if v is None:
                return None
        return v
    return f


def spec_of(g, gs, h, hs, c):
    return {"form": "REC", "g": X._r(g), "h": X._r(h), "c": c, "size": gs + hs + 1}


def _holds(spec, pts):
    p = predictor(spec)
    return all(p(x) == y for x, y in pts)


def verify_fresh(spec, obs, n, rng_pts):
    """independent observations: n fresh points (not seen) asked and compared (counterexample test)"""
    p = predictor(spec)
    used = 0
    for x in rng_pts:
        if used >= n:
            break
        if x in obs.known:
            continue
        y = obs.y(x)
        if y is None:
            return False, used
        used += 1
        if p(x) != y:
            return False, used
    return used >= n, used


SMALL = 7          # (AR47 run 1; AR47b uses SMALL_B through invent_small) recursion grounds at small inputs: labels at 0..SMALL give (x, f(x), f(g(x))) for every measure


def _probe_small(obs, info):
    """ask the labels at 0..SMALL (shared by every measure: one observation set, not one per hypothesis)"""
    for x in range(0, CONF["small"] + 1):
        if x not in obs.known:
            info["probe_queries"] = info.get("probe_queries", 0) + 1
            if obs.y(x) is None:
                return False
    return True


def _known(obs):
    out = {x: y for x, y in obs.all if y is not None}
    out.update({x: y for x, y in obs.known.items() if y is not None and not isinstance(y, object.__class__)})
    return {x: y for x, y in out.items() if isinstance(x, int) and isinstance(y, int)}


CONF = {"small": SMALL, "pairs": M_PAIRS, "verify": 2}   # AR47b: small 5, pairs 5, verify 1 (fits the queries C29R leaves)


def discover(obs, cpu_budget, n_verify=None):
    """relational invention; returns (spec, info) or (None, info)"""
    n_verify = CONF["verify"] if n_verify is None else n_verify
    t0 = time.process_time()
    info = {"measures_tried": 0, "relations_tried": 0}
    if not _probe_small(obs, info):
        info["reason"] = "no queries left for the small-input probe"; info["cpu"] = round(time.process_time() - t0, 3)
        return None, info
    K = _known(obs)
    c = K.get(0)
    cands = []
    for g, gsz in measures():
        if time.process_time() - t0 > cpu_budget:
            info["reason"] = "cpu budget"; break
        info["measures_tried"] += 1
        pairs = [(x, K[x], K[X.ev_x(g, x)]) for x in sorted(K) if x > 0 and X.ev_x(g, x) in K]
        if len(pairs) < CONF["pairs"]:
            continue
        us, ys, rs = tuple(p[0] for p in pairs), tuple(p[1] for p in pairs), tuple(p[2] for p in pairs)
        for t, s, v in X.matches([("u", us), ("r", rs)], lambda t, i: X.ev_xr(t, us[i], rs[i]), H_SIZE, ys):
            if t in ("u", "r", "x") or "'r'" not in repr(X._r(t)):
                continue
            info["relations_tried"] += 1
            spec = spec_of(g, gsz, t, s, c)
            if _holds(spec, list(K.items())):
                cands.append(spec)
                break
    cands.sort(key=lambda sp: sp["size"])                  # the shortest self-relation that explains every observation
    info["candidates"] = len(cands)
    for spec in cands[:2]:
        ok, used = verify_fresh(spec, obs, n_verify, [3 + 7 * i for i in range(2, 80)] + [997, 1999, 4096 + 13])
        info["verify_queries"] = info.get("verify_queries", 0) + used
        if ok:
            info["cpu"] = round(time.process_time() - t0, 3)
            return spec, info
    info["cpu"] = round(time.process_time() - t0, 3)
    return None, info


def standard(obs, cpu_budget, n_verify=None):
    """the comparison: enumerate whole REC programs of the same grammar (g, h, c=f(0)) against the given observations"""
    n_verify = CONF["verify"] if n_verify is None else n_verify
    t0 = time.process_time()
    info = {"programs_tried": 0}
    if not _probe_small(obs, info):                    # the same information as the relational arm
        info["reason"] = "no queries left for the small-input probe"; return None, info
    K = _known(obs)
    c = K.get(0)
    pts = sorted(K.items())
    hs = [(t, s) for t, s in S7.syntactic_terms(["u", "r"], H_SIZE) if "'r'" in repr(X._r(t)) and t not in ("u", "r")]
    for size in range(2, G_SIZE + H_SIZE + 1):
        for g, gsz in measures():
            for h, hsz in hs:
                if gsz + hsz != size:
                    continue
                if time.process_time() - t0 > cpu_budget:
                    info["reason"] = "cpu budget"; info["cpu"] = round(time.process_time() - t0, 3)
                    return None, info
                info["programs_tried"] += 1
                spec = spec_of(g, gsz, h, hsz, c)
                if _holds(spec, pts):
                    ok, used = verify_fresh(spec, obs, n_verify, [3 + 7 * i for i in range(1, 80)] + [997, 1999, 4096 + 13])
                    info["verify_queries"] = used
                    if ok:
                        info["cpu"] = round(time.process_time() - t0, 3)
                        return spec, info
    info["cpu"] = round(time.process_time() - t0, 3)
    return None, info
