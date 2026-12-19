"""AR48: structural transfer of an acquired self-relation (contract results/L3/L3_AR48_CONTRACT.md).

Source knowledge = REC laws the engine itself returned in another domain (AR47b: nat, S13). Nothing about the target
domain's operations is given; no correspondence between domains is given.

What is carried over (domain-independent, computed from the source law alone):
  - the FORM: the answer at x is a relation h(x, f(g(x))) with a measure g that decreases the domain's size;
  - the measure's CONTRACTION SIGNATURE: (a, b) with size(g(x)) ~ a * size(x) + b, measured at sizes 64 and 128.
    size is the domain's declared well-founded size (nat: the value; list: the length) - the same declaration every
    arm uses to decide what "decreasing" means.
In the target domain the measures are the target's own L2 terms (size <= 2) that decrease its size; the relation h is
the target's own C1 fragment over (u, r). The transfer only (1) opens the form in the target domain (gate) and
(2) orders the target's measures by distance to the source signatures. GEN (comparison) opens the form by declaration
and orders measures simplest first; NOSRC (removal) has no source law, so the form is not opened."""
import math, random, time
import loop2, l3s5_axiom as X, l3s7_axiom as S7

DEPTH = 256
G_SIZE, H_SIZE = 2, 3
SIZES = (64, 128)
CONF = {"pairs": 5, "verify": 1}
SIZE = {"nat": lambda v: v, "list": len}
_M = {}


def _sample_lists(n, k, seed):
    r = random.Random(seed)
    return [tuple(r.randrange(4) for _ in range(n)) for _ in range(k)]


def _universe(maxlen):
    out, fr = [()], [()]
    for _ in range(maxlen):
        fr = [t + (s,) for t in fr for s in range(4)]
        out += fr
    return out


def measures(dom):
    """decreasing measures of the target domain: L2 terms over x (size <= G_SIZE), g(empty) = empty, size strictly
    decreases on every checked input of size >= 1; one representative per behaviour; simplest first"""
    if dom in _M:
        return _M[dom]
    assert dom == "list"
    chk = _universe(5) + [l for n in (8, 13, 21) for l in _sample_lists(n, 20, f"M{n}")]
    beh = _universe(4) + _sample_lists(9, 30, "B9")
    out, seen = [], set()
    for t, s in S7.syntactic_terms(["x"], G_SIZE):
        if t == "x":
            continue
        try:
            if X.ev_x(t, ()) != ():
                continue
            ok = True
            for x in chk:
                if not x:
                    continue
                v = X.ev_x(t, x)
                if not isinstance(v, tuple) or not len(v) < len(x):
                    ok = False; break
            if not ok:
                continue
            key = tuple(X.ev_x(t, x) for x in beh)
        except Exception:
            continue
        if key in seen:
            continue
        seen.add(key)
        out.append((t, s))
    _M[dom] = out
    return out


def signature(g, dom):
    """(a, b): size(g(x)) ~ a * size(x) + b at sizes 64 and 128 (lists: mean over 8 random lists of that length)"""
    g = X._lit(g) if isinstance(g, str) else g
    vals = []
    for n in SIZES:
        if dom == "nat":
            vals.append(X.ev_x(g, n))
        else:
            vals.append(sum(len(X.ev_x(g, x)) for x in _sample_lists(n, 8, f"S{n}")) / 8.0)
    a = (vals[1] - vals[0]) / (SIZES[1] - SIZES[0])
    return (round(a, 3), round(vals[0] - a * SIZES[0], 2))


def _dist(s, t):
    la = lambda a: math.log2(a) if a > 0 else -10.0
    return abs(la(s[0]) - la(t[0])) * 10 + abs(s[1] - t[1])


def source_signatures(foreign):
    """signatures of the source laws' measures, each in its own domain (computed in that domain)"""
    sigs = []
    for e in foreign:
        sp = e.get("spec") or {}
        if sp.get("form") != "REC":
            continue
        d = e.get("dom", "nat")
        prev = loop2.DOM.get("name") if loop2.DOM else None
        import loop3
        loop3.set_dom(d)
        try:
            sigs.append(signature(sp["g"], d))
        finally:
            if prev:
                loop3.set_dom(prev)
    return sigs


def order(dom, sigs):
    ms = measures(dom)
    if not sigs:
        return list(ms)
    sc = [(min(_dist(signature(t, dom), s) for s in sigs), i) for i, (t, _) in enumerate(ms)]
    return [ms[i] for _, i in sorted(sc)]


# ---------------------------------------------------------------- list REC
def predictor(spec):
    g, h, c = X._lit(spec["g"]), X._lit(spec["h"]), tuple(spec["c"])

    def f(x):
        if not isinstance(x, tuple):
            return None
        chain, cur = [], x
        while len(cur) > 0:
            try:
                n = X.ev_x(g, cur)
            except Exception:
                return None
            if not isinstance(n, tuple) or not len(n) < len(cur) or len(chain) > DEPTH:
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
    return {"form": "REC", "dom": "list", "g": X._r(g), "h": X._r(h), "c": list(c), "size": gs + hs + 1}


def _known(obs):
    out = {x: y for x, y in obs.all if y is not None}
    out.update({x: y for x, y in obs.known.items() if y is not None})
    return {x: y for x, y in out.items() if isinstance(x, tuple) and isinstance(y, tuple)}


VPOOL = [l for n in (6, 7, 8, 9, 10, 11, 12) for l in _sample_lists(n, 3, f"V{n}")]


_SYN = []


def _class_members(us, rs, ys):
    """every relation h(u, r) (size <= H_SIZE, uses r) that reproduces the pairs: the matched class's representative
    first (X.matches, observational equivalence on the pairs), then the other members of that class - the pairs alone
    do not decide which member holds on inputs whose chain leaves the pairs"""
    reps = [(t, s) for t, s, v in X.matches([("u", us), ("r", rs)], lambda t, i: X.ev_xr(t, us[i], rs[i]), H_SIZE, ys)]
    if not reps:
        return
    for t, s in reps:
        if t not in ("u", "r", "x") and "'r'" in repr(X._r(t)):
            yield t, s
    if not _SYN:
        _SYN.extend((t, s) for t, s in S7.syntactic_terms(["u", "r"], H_SIZE) if "'r'" in repr(t) and t != "r")
    seen = {t for t, _ in reps}
    for t, s in _SYN:
        if t in seen:
            continue
        ok = True
        for u, r, y in zip(us, rs, ys):
            try:
                if X.ev_xr(t, u, r) != y:
                    ok = False; break
            except Exception:
                ok = False; break
        if ok:
            yield t, s


def discover(obs, cpu_budget, ms):
    """the same relational step as AR47 (pairs (x, f(x), f(g(x))) -> C1 match over (u, r)), measures in the given
    order; f(g(x)) labels that are missing are asked (counted). Returns (spec, info) or (None, info)."""
    t0 = time.process_time()
    info = {"measures_tried": 0, "pair_queries": 0, "relations_tried": 0, "order_head": [X._r(t) for t, _ in ms[:3]]}
    if () not in obs.known:
        info["pair_queries"] += 1
        if obs.y(()) is None:
            info["reason"] = "no queries left"; info["cpu"] = round(time.process_time() - t0, 3); return None, info
    for g, gs in ms:
        if time.process_time() - t0 > cpu_budget:
            info["reason"] = "cpu budget"; break
        K = _known(obs)
        c = K.get(())
        if c is None:
            break
        info["measures_tried"] += 1
        xs = sorted((x for x in K if x), key=lambda x: (len(x), x))
        pairs, dead = [], False
        for x in xs:
            gx = X.ev_x(g, x)
            if gx not in K:
                continue
            pairs.append((x, K[x], K[gx]))
        for x in xs:                                     # ask the missing f(g(x)), shortest x first
            if len(pairs) >= CONF["pairs"]:
                break
            gx = X.ev_x(g, x)
            if gx in K or any(p[0] == x for p in pairs):
                continue
            info["pair_queries"] += 1
            y = obs.y(gx)
            if y is None:
                dead = True; break
            K[gx] = y
            pairs.append((x, K[x], y))
        if len(pairs) < CONF["pairs"]:                   # (all known pairs are matched: a class representative
            if dead:                                     #  on few pairs need not be the law that holds everywhere)
                info["reason"] = "no queries left"; break
            continue
        us, ys, rs = tuple(p[0] for p in pairs), tuple(p[1] for p in pairs), tuple(p[2] for p in pairs)
        for t, s in _class_members(us, rs, ys):
            info["relations_tried"] += 1
            spec = spec_of(g, gs, t, s, c)
            p = predictor(spec)
            K2 = _known(obs)
            if all(p(x) == y for x, y in K2.items()):
                ok, used = True, 0
                for x in VPOOL:
                    if used >= CONF["verify"]:
                        break
                    if x in K2:
                        continue
                    y = obs.y(x); used += 1
                    if y is None or p(x) != y:
                        ok = False; break
                info["verify_queries"] = info.get("verify_queries", 0) + used
                if ok and used >= CONF["verify"]:
                    info["cpu"] = round(time.process_time() - t0, 3); info["measure_rank"] = info["measures_tried"]
                    return spec, info
                break
    info["cpu"] = round(time.process_time() - t0, 3)
    return None, info
