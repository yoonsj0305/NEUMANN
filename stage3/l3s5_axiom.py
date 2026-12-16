"""L3-SR5: one law language + least-fixed-point deduction across rel / nat / list (contract L3_SR5_CONTRACT.md,
a22cc6c1). Laws are fitted on the labelled task data (train/test/valid, with queries where a law refers to y at
another point) and must also hold on the self-generated observations (200 labelled by queries); the first law system
in a fixed order of language complexity that reproduces every observation is the axiom system.
Order: L2 direct -> L1 point inclusion (rel) -> L3 recurrence -> L4 guarded (x) -> L4 guarded (x, y(h x)) ->
C1 concept reuse (multi-level) -> C2 concept invention (rel). Family names are used only to fetch data / label output.
Usage: python3 l3s5_axiom.py dom out.json"""
import ast, itertools, json, sys, time
import loop2, loop3, loop3_suite as S, l3_learn as L, l3s4_axiom as A

SEEDS = ["dev1", "dev2", "dev3", "dev4"]
COMMIT = open("results/LOOP3_SUITE_COMMIT.txt").read().strip().split("=")[1]


def dev_families(dom):
    return [f for f in sorted(S.FAMILIES[dom]) if S.split(dom, f, COMMIT) == "dev"]


# ---------------------------------------------------------------- term enumeration (yields every target match)
CAP_HITS = [0]     # AR3: enumerations cut by their cap (completeness flag for reuse)
COMPOSE, CHECK = False, False       # SR16: compose children's value vectors (exact); CHECK compares with ev (test only)


def _enum_compose(leaves, ev, k, cap):
    """the same enumeration as enum_terms, but a candidate's vector is computed from its children's vectors instead of
    re-evaluating the whole term on every point. Exact for the two leaf conventions used by every caller:
    leaves ["x"] with ev = ev_x (loop2.safe: intermediate values unchecked, final None / big -> None) and leaves
    ["u", "r"] with ev = ev_xr (l3_learn.ev2: None / exception / big -> None at every node)."""
    kind = "x" if len(leaves) == 1 else "xr"
    EXC = _EXC
    U, B, big = loop2.UNARY, loop2.BINARY, loop2.DOM["big"]
    N = len(leaves[0][1])

    def fin(raw):
        return tuple(None if (a is EXC or a is None or big(a)) else a for a in raw)

    by = {0: [(name, v, v) for name, v in leaves]}
    seen = {v for _, v in leaves}
    n = 0
    for name, v in leaves:
        yield name, 0, v
    for s in range(1, k + 1):
        cur = []
        cands = [(op, p) for op in U for p in by[s - 1]]
        cands += [(op, p, q) for op in B for s1 in range(s) for p in by[s1] for q in by[s - 1 - s1]]
        for c in cands:
            n += 1
            if n > cap:
                CAP_HITS[0] += 1
                return
            if len(c) == 2:
                op, (pt, _, pr) = c; f = U[op]; t = (op, pt)
                raw = []
                for a in pr:
                    if a is EXC or (kind == "xr" and a is None):
                        raw.append(EXC if kind == "x" else None); continue
                    try:
                        w = f(a)
                    except Exception:
                        w = EXC if kind == "x" else None
                    if kind == "xr" and w is not None and big(w):
                        w = None
                    raw.append(w)
            else:
                op, (pt, _, pr), (qt, _, qr) = c; f = B[op]; t = (op, pt, qt)
                raw = []
                for a, b in zip(pr, qr):
                    if a is EXC or b is EXC or (kind == "xr" and (a is None or b is None)):
                        raw.append(EXC if kind == "x" else None); continue
                    try:
                        w = f(a, b)
                    except Exception:
                        w = EXC if kind == "x" else None
                    if kind == "xr" and w is not None and big(w):
                        w = None
                    raw.append(w)
            v = fin(raw) if kind == "x" else tuple(raw)
            if CHECK:
                assert v == tuple(ev(t, i) for i in range(N)), (t, v)
            if all(x is None for x in v) or v in seen:
                continue
            seen.add(v); cur.append((t, v, tuple(raw)))
            yield t, s, v
        by[s] = cur


class _Exc:
    pass


_EXC = _Exc()


def enum_terms(leaves, ev, k, cap=150000):
    """bottom-up over leaves [(name, vector)], one term per value vector; yields (term, size, vector) for every new
    vector in size order (callers test targets / masks). cap bounds the number of candidate evaluations."""
    if COMPOSE and [nm for nm, _ in leaves] in (["x"], ["u", "r"]):
        yield from _enum_compose(leaves, ev, k, cap)
        return
    by = {0: list(leaves)}
    seen = {v for _, v in leaves}
    n = 0
    for name, v in leaves:
        yield name, 0, v
    for s in range(1, k + 1):
        cur = []
        cands = [(op, p) for op in loop2.UNARY for p, _ in by[s - 1]]
        cands += [(op, p, q) for op in loop2.BINARY for s1 in range(s) for p, _ in by[s1] for q, _ in by[s - 1 - s1]]
        for t in cands:
            n += 1
            if n > cap:
                CAP_HITS[0] += 1
                return
            v = tuple(ev(t, i) for i in range(len(leaves[0][1])))
            if all(x is None for x in v) or v in seen:
                continue
            seen.add(v); cur.append((t, v))
            yield t, s, v
        by[s] = cur


# AR3 b (B2): exact reuse of enumeration state. With COMPOSE the enumeration enum_terms(leaves, ev, k, cap) for leaves
# ["x"] / ["u", "r"] is a pure function of (leaves, k, cap). Every search that asks "which terms give ys on these points"
# (discovery, rival search, revision) reads one shared stream: the matches found so far and the suspended enumeration,
# continued from where it stopped (the search boundary). None = off. Reset per task.
STREAMS = None
LISTS = None          # full enumerations materialised by guarded() (bounded)
MAXGEN, MAXLIST = 8, 6
SSTAT = [0, 0]        # stream reads that found an existing stream / started a new one (diagnosis)


def _pure(leaves):
    return COMPOSE and [nm for nm, _ in leaves] in (["x"], ["u", "r"])


def _matching(gen, ys, n):
    for t, s, v in gen:
        if tuple(v[:n]) == ys:
            yield t, s, v


GOAL = False          # AR5 E-B: goal-directed last level (exact): candidates of the last size are tested point by point


def _source(leaves, ev, k, cap, ys, n):
    if GOAL and _pure(leaves):
        return _enum_goal(leaves, k, cap, ys, n)
    return _matching(enum_terms(leaves, ev, k, cap), ys, n)


def _enum_goal(leaves, k, cap, ys, n):
    """the matches of _enum_compose(leaves, ., k, cap) against ys on the first n points, in the same order and with the
    same cap accounting. Levels below k are built in full (they are children); a candidate of the last level is
    evaluated on the labelled points first and dropped at the first mismatch (it cannot be a match, and a non-matching
    vector never decides whether a matching one is new). GSTAT counts last-level point evaluations."""
    kind = "x" if len(leaves) == 1 else "xr"
    EXC = _EXC
    U, B, big = loop2.UNARY, loop2.BINARY, loop2.DOM["big"]
    N = len(leaves[0][1])

    def one(c, i):
        if len(c) == 2:
            op, (pt, _, pr) = c
            a = pr[i]
            if a is EXC or (kind == "xr" and a is None):
                return EXC if kind == "x" else None
            try:
                w = U[op](a)
            except Exception:
                return EXC if kind == "x" else None
        else:
            op, (pt, _, pr), (qt, _, qr) = c
            a, b = pr[i], qr[i]
            if a is EXC or b is EXC or (kind == "xr" and (a is None or b is None)):
                return EXC if kind == "x" else None
            try:
                w = B[op](a, b)
            except Exception:
                return EXC if kind == "x" else None
        if kind == "xr" and w is not None and big(w):
            return None
        return w

    def fin1(a):
        return None if (a is EXC or a is None or big(a)) else a

    # AR15 P0-B: candidates of the last level that are monotone by composition closure (a monotone operation over
    # monotone children) cannot give ys when ys is not monotone on two labelled points (witness). Skipped without
    # evaluation; they still count towards the cap, so the matches and the cap accounting are unchanged (exact).
    M = MONO
    skip = None
    if M is not None and kind == "xr":
        uv, leq = leaves[0][1], M["leq"]
        wit = any(leq(uv[i], uv[j]) and not leq(ys[i], ys[j]) for i in range(n) for j in range(n) if i != j)
        if wit:
            ops, lf, memo = M["ops"], M["leaf"], {}

            def mono(t):
                if isinstance(t, str):
                    return lf.get(t, False)
                if t not in memo:
                    memo[t] = t[0] in ops and all(mono(a) for a in t[1:])
                return memo[t]
            skip = lambda c: c[0] in ops and all(mono(ch[0]) for ch in c[1:])
    # rebuild the lower levels exactly as _enum_compose does (we need their raw vectors as children)
    by = {0: [(name, v, v) for name, v in leaves]}
    seen = {v for _, v in leaves}
    nc = 0
    for name, v in leaves:
        if v[:n] == ys:
            yield name, 0, v
    for s in range(1, k + 1):
        cur = []
        cands = [(op, p) for op in U for p in by[s - 1]]
        cands += [(op, p, q) for op in B for s1 in range(s) for p in by[s1] for q in by[s - 1 - s1]]
        last = s == k
        for c in cands:
            nc += 1
            if nc > cap:
                CAP_HITS[0] += 1
                return
            if last:
                if skip is not None and skip(c):
                    MSTAT[0] += 1
                    continue
                ok = True
                for i in range(n):
                    GSTAT[0] += 1
                    w = one(c, i)
                    if (fin1(w) if kind == "x" else w) != ys[i]:
                        ok = False
                        break
                if not ok:
                    continue
                raw = [one(c, i) for i in range(N)]
            else:
                raw = [one(c, i) for i in range(N)]
                GSTAT[1] += N
            v = tuple(fin1(a) for a in raw) if kind == "x" else tuple(raw)
            t = (c[0], c[1][0]) if len(c) == 2 else (c[0], c[1][0], c[2][0])
            if all(x is None for x in v) or v in seen:
                continue
            seen.add(v)
            if not last:
                cur.append((t, v, tuple(raw)))
            if v[:n] == ys:
                yield t, s, v
        by[s] = cur


GSTAT = [0, 0]        # last-level point evaluations / lower-level point evaluations (diagnosis)
MONO = None           # AR15 P0-B: {"leq": order, "ops": monotone operations (observed), "leaf": {leaf: monotone}} or None
MSTAT = [0]           # last-level candidates skipped as monotone by closure


def matches(leaves, ev, k, ys, cap=150000):
    """(t, s, v) of enum_terms(leaves, ev, k, cap) with v[:len(ys)] == ys, in enumeration order (exact either way)"""
    ys = tuple(ys); n = len(ys)
    if STREAMS is None or not _pure(leaves):
        yield from _source(leaves, ev, k, cap, ys, n)
        return
    key = (tuple(leaves), k, cap, ys)
    st = STREAMS.get(key)
    SSTAT[0 if st is not None else 1] += 1
    if st is None:
        st = STREAMS[key] = {"m": [], "gen": None, "done": False, "capped": False}
    i = 0
    while True:
        if i < len(st["m"]):
            yield st["m"][i]; i += 1; continue
        if st["done"]:
            if st["capped"]:
                CAP_HITS[0] += 1                    # the cut is part of the answer for every reader (completeness)
            return
        if st["gen"] is None:                        # first reader, or the suspended enumeration was released
            g = _source(leaves, ev, k, cap, ys, n)
            for _ in range(len(st["m"])):
                next(g)
            st["gen"] = g
            live = [s for s in STREAMS.values() if s["gen"] is not None and s is not st]
            for s in live[:max(0, len(live) - MAXGEN + 1)]:
                s["gen"] = None                      # bounded memory: release the oldest suspended enumerations
        c0 = CAP_HITS[0]
        nxt = next(st["gen"], None)
        if nxt is None:
            st["done"], st["gen"], st["capped"] = True, None, CAP_HITS[0] != c0
            return
        st["m"].append(nxt)


def enum_list(leaves, ev, k, cap):
    """list(enum_terms(...)), shared when pure (exact); the cap hit is replayed for every reader"""
    if LISTS is None or not _pure(leaves):
        return list(enum_terms(leaves, ev, k, cap))
    key = (tuple(leaves), k, cap)
    if key not in LISTS:
        c0 = CAP_HITS[0]
        LISTS[key] = (list(enum_terms(leaves, ev, k, cap)), CAP_HITS[0] != c0)
        while len(LISTS) > MAXLIST:
            LISTS.pop(next(iter(LISTS)))
    else:
        LISTS[key] = LISTS.pop(key)                  # recency
        if LISTS[key][1]:
            CAP_HITS[0] += 1
    return LISTS[key][0]


MEMO = None          # SR16: session evidence store {(term, x[, r]): value}; None = off. Terms are pure functions.


def ev_x(t, x):
    if t == "x":
        return x
    if MEMO is None:
        return loop2.safe(t, x, [])
    k = (0, t, x)
    try:
        return MEMO[k]
    except KeyError:
        v = MEMO[k] = loop2.safe(t, x, [])
        return v


def ev_xr(t, x, r):
    if MEMO is None:
        return L.ev2(t, x, r)
    k = (1, t, x, r)
    try:
        return MEMO[k]
    except KeyError:
        v = MEMO[k] = L.ev2(t, x, r)
        return v


# ---------------------------------------------------------------- law systems -> predictors (shared with evaluator)
def predictor(spec, concepts=None):
    """build x -> value from a law-system spec (pure data)"""
    f = spec["form"]
    if f == "L1":
        return A.model_fn({"kind": spec["kind"], "axioms": spec["axioms"]})
    if f == "L2":
        t = ast.literal_eval(spec["t"]) if spec["t"] != "x" else "x"
        return lambda x: ev_x(t, x)
    if f in ("L3", "L4r"):
        h = loop2.UNARY[spec["h"]]
        base = {ast.literal_eval(k): v for k, v in spec["base"]}
        st = _parsed_step(spec) if COMPOSE else (lambda x, r: step(spec, x, r))
        def rec(x, depth=0):
            if depth > 400:
                return None
            w = h(x)
            if w is None:
                return None
            if w == x:
                return base.get(x)
            r = rec(w, depth + 1)
            if r is None:
                return None
            return st(x, r)
        return rec
    if f == "L4x":
        a, b, p, q = (_lit(spec[k]) for k in ("a", "b", "p", "q"))
        return lambda x: (lambda pv, qv: None if pv is None or qv is None else ev_x(a if pv == qv else b, x))(ev_x(p, x), ev_x(q, x))
    if f in ("C1", "C2"):
        z = predictor(spec["concept"]) if f == "C1" else invented(spec["laws"])
        t = _lit(spec["t"])
        return lambda x: (lambda zv: None if zv is None else ev_xr(t, x, zv))(z(x))
    raise ValueError(f)


def _lit(s):
    return s if s in ("x", "u", "r") else ast.literal_eval(s)


def step(spec, x, r):
    if spec["form"] == "L3":
        return ev_xr(_lit(spec["t"]), x, r)
    a, b, p, q = (_lit(spec[k]) for k in ("a", "b", "p", "q"))
    pv, qv = ev_xr(p, x, r), ev_xr(q, x, r)
    if pv is None or qv is None:
        return None
    return ev_xr(a if pv == qv else b, x, r)


def _parsed_step(spec):
    """SR16: the law text is parsed once per predictor instead of on every recursion step (same values as step)"""
    if spec["form"] == "L3":
        t = _lit(spec["t"])
        return lambda x, r: ev_xr(t, x, r)
    a, b, p, q = (_lit(spec[k]) for k in ("a", "b", "p", "q"))

    def g(x, r):
        pv, qv = ev_xr(p, x, r), ev_xr(q, x, r)
        if pv is None or qv is None:
            return None
        return ev_xr(a if pv == qv else b, x, r)
    return g


def invented(laws):
    lows = [_lit(l) for l in laws]
    return lambda x: A.least_model(lows, x)


# ---------------------------------------------------------------- fitting
class Obs:
    def __init__(self, dom, fam, seed):
        self.ref = S.FAMILIES[dom][fam]
        task = S.make_task(loop2.DOM, self.ref, f"{seed}:{fam}")
        self.fit = [(x, y) for p in ("train", "test", "valid") for x, y in task[p]]
        self.known = dict(self.fit)
        self.queries = 0
        self.all = list(self.fit)
        for x in L.af_inputs(dom):
            self.all.append((x, self.y(x)))

    def y(self, v):
        if v not in self.known:
            self.queries += 1
            try:
                self.known[v] = self.ref(v)
            except Exception:
                self.known[v] = None
        return self.known[v]


def holds(pred, obs):
    for x, y in obs.all:
        try:
            if pred(x) != y:
                return False
        except Exception:
            return False
    return True


def fit_L2(obs):
    xs = [x for x, _ in obs.fit]; ys = tuple(y for _, y in obs.fit)
    for t, s, v in enum_terms([("x", tuple(xs))], lambda t, i: ev_x(t, xs[i]), 4):
        if v == ys:
            spec = {"form": "L2", "t": repr(t) if t != "x" else "x", "size": s}
            if holds(predictor(spec), obs):
                return spec
    return None


def fit_L1(obs):
    T = A.terms()
    sysd = A.axiomatize(obs.all, T)
    if sysd["kind"] is None:
        return None
    return {"form": "L1", "kind": sysd["kind"], "axioms": sysd["axioms"], "necessary": sysd["necessary"]}


def converging(h, xs):
    for x in xs:
        u = x
        for _ in range(200):
            w = h(u)
            if w is None or loop2.DOM["big"](w):
                return False
            if w == u:
                break
            u = w
        else:
            return False
    return True


def chain_points(h, xs):
    pts, base = [], set()
    seen = set()
    for x in xs:
        u = x
        while u not in seen:
            seen.add(u)
            w = h(u)
            if w == u:
                base.add(u)
                break
            pts.append(u)
            u = w
    return pts, base


def fit_L3(obs):
    xs = [x for x, _ in obs.fit]
    for hname, h in loop2.UNARY.items():
        if not converging(h, [x for x, _ in obs.all]) or all(h(x) == x for x in xs):
            continue
        pts, base = chain_points(h, xs)
        if not pts:
            continue
        ys = tuple(obs.y(u) for u in pts); rs = [obs.y(h(u)) for u in pts]
        if any(v is None for v in ys) or any(v is None for v in rs):
            continue
        leaves = [("u", tuple(pts)), ("r", tuple(rs))]
        for t, s, v in enum_terms(leaves, lambda t, i: ev_xr(t, pts[i], rs[i]), 4):
            if v == ys and t not in ("u",):
                spec = {"form": "L3", "h": hname, "t": repr(t) if t not in ("u", "r") else t, "size": s,
                        "base": [[repr(b), obs.y(b)] for b in sorted(_all_bases(h, obs), key=repr)]}
                if holds(predictor(spec), obs):
                    return spec
    return None


def _all_bases(h, obs):
    _, base = chain_points(h, [x for x, _ in obs.all])
    return base


GUARD_LAZY = False      # AR8 D: same output sequence; the guard table is built only when a branch pair needs a guard,
GSTATS = [0, 0, 0]     # and only as far as the consumer reads (counts: calls, calls without any branch pair, guard pairs)


def guarded(leaves, ev, ys, kb=3, kg=2):
    """(a, b, p, q) with a on the examples where p == q and b elsewhere; terms by size, guards size <= kg"""
    if GUARD_LAZY:
        yield from _guarded_lazy(leaves, ev, ys, kb, kg)
        return
    N = len(ys); ALL = (1 << N) - 1
    terms_ = enum_list(leaves, ev, kb, 40000)                # change 1: memory bound for guarded laws (AR3: shared)
    match = []
    for t, s, v in terms_:
        m = 0
        for i in range(N):
            if v[i] == ys[i]:
                m |= 1 << i
        if m:
            match.append((t, s, m))
    gl = [(t, v) for t, s, v in terms_ if s <= kg]
    eqs = {}
    for (t1, v1), (t2, v2) in itertools.combinations(gl, 2):
        e = 0
        for i in range(N):
            if v1[i] is not None and v1[i] == v2[i]:
                e |= 1 << i
        if e not in eqs and e not in (0, ALL):
            eqs[e] = (t1, t2)
    match.sort(key=lambda z: z[1])
    for a, sa, ma in match:
        for b, sb, mb in match:
            if a == b or ma | mb != ALL:
                continue
            need1, need0 = ma & ~mb, mb & ~ma
            for e, (p, q) in eqs.items():
                if need1 & ~e or need0 & e:
                    continue
                if (ma & e) | (mb & ~e & ALL) == ALL:
                    yield a, b, p, q


def _guarded_lazy(leaves, ev, ys, kb, kg):
    """AR8 D: the conditional law is derived from the observations its branches leave unexplained. Branch pairs (a, b)
    that together explain every example come first (same order as guarded); the equality guards (p, q) are produced in
    the same insertion order as guarded's table, but only while a branch pair is being served. No branch pair -> no
    guard is enumerated. Identical yields in identical order."""
    GSTATS[0] += 1
    N = len(ys); ALL = (1 << N) - 1
    terms_ = enum_list(leaves, ev, kb, 40000)
    match = []
    for t, s, v in terms_:
        m = 0
        for i in range(N):
            if v[i] == ys[i]:
                m |= 1 << i
        if m:
            match.append((t, s, m))
    match.sort(key=lambda z: z[1])
    pairs = ((a, b, ma, mb) for a, sa, ma in match for b, sb, mb in match if a != b and ma | mb == ALL)
    first = next(pairs, None)
    if first is None:
        GSTATS[1] += 1
        return
    gl = [(t, v) for t, s, v in terms_ if s <= kg]
    combos = itertools.combinations(gl, 2)
    seen, table = set(), []

    def eqs():
        i = 0
        while True:
            if i < len(table):
                yield table[i]; i += 1; continue
            for (t1, v1), (t2, v2) in combos:
                GSTATS[2] += 1
                e = 0
                for j in range(N):
                    if v1[j] is not None and v1[j] == v2[j]:
                        e |= 1 << j
                if e not in seen and e not in (0, ALL):
                    seen.add(e); table.append((e, (t1, t2)))
                    break
            else:
                return
    for a, b, ma, mb in itertools.chain([first], pairs):
        need1, need0 = ma & ~mb, mb & ~ma
        for e, (p, q) in eqs():
            if need1 & ~e or need0 & e:
                continue
            if (ma & e) | (mb & ~e & ALL) == ALL:
                yield a, b, p, q


def _r(t):
    return t if t in ("x", "u", "r") else repr(t)


def fit_L4x(obs):
    xs = [x for x, _ in obs.fit]; ys = [y for _, y in obs.fit]
    for k, (a, b, p, q) in enumerate(guarded([("x", tuple(xs))], lambda t, i: ev_x(t, xs[i]), ys)):
        if k > 300:
            break
        spec = {"form": "L4x", "a": _r(a), "b": _r(b), "p": _r(p), "q": _r(q)}
        if holds(predictor(spec), obs):
            return spec
    return None


def fit_L4r(obs):
    xs = [x for x, _ in obs.fit]
    for hname, h in loop2.UNARY.items():
        if not converging(h, [x for x, _ in obs.all]) or all(h(x) == x for x in xs):
            continue
        pts, base = chain_points(h, xs)
        if not pts:
            continue
        ys = [obs.y(u) for u in pts]; rs = [obs.y(h(u)) for u in pts]
        if any(v is None for v in ys + rs):
            continue
        leaves = [("u", tuple(pts)), ("r", tuple(rs))]
        for k, (a, b, p, q) in enumerate(guarded(leaves, lambda t, i: ev_xr(t, pts[i], rs[i]), ys)):
            if k > 300:
                break
            spec = {"form": "L4r", "h": hname, "a": _r(a), "b": _r(b), "p": _r(p), "q": _r(q),
                    "base": [[repr(bb), obs.y(bb)] for bb in sorted(_all_bases(h, obs), key=repr)]}
            if holds(predictor(spec), obs):
                return spec
    return None


def fit_concept(obs, concept_specs, invented_laws=None):
    """y = t(x, z(x)) with z a concept (an other family's law system, or an invented least model)"""
    xs = [x for x, _ in obs.fit]; ys = tuple(y for _, y in obs.fit)
    for name, cs in concept_specs:
        z = predictor(cs) if invented_laws is None else invented(cs)    # cs = list of law texts when invented
        zs = [z(x) for x in xs]
        if any(v is None for v in zs):
            continue
        leaves = [("u", tuple(xs)), ("r", tuple(zs))]
        for t, s, v in enum_terms(leaves, lambda t, i: ev_xr(t, xs[i], zs[i]), 3, cap=60000):
            if v == ys:
                spec = ({"form": "C1", "concept_family": name, "concept": cs} if invented_laws is None else
                        {"form": "C2", "laws": cs}) | {"t": _r(t), "size": s}
                if holds(predictor(spec), obs):
                    return spec
    return None


def invent_concepts(obs, max_pairs=40000):
    """C2: candidate unobserved concepts z = least model of 1-2 monotone lower laws over (x, z), size <= 2 each,
    at least one law without z; de-duplicated by behaviour on the task inputs; ordered by total law size"""
    T = [(t, s) for t, s in A.terms(2) if -1 not in A.polarity(t)]
    base = [(t, s) for t, s in T if "y" not in repr(t)]
    rest = [(t, s) for t, s in T]
    xs = [x for x, _ in obs.fit]
    cands = [((b,), sb) for b, sb in base] + [((b, r), sb + sr) for (b, sb) in base for (r, sr) in rest if r != b]
    cands.sort(key=lambda z: z[1])
    seen = set(); out = []
    for laws, s in cands[:max_pairs]:
        lows = list(laws)
        beh = tuple(A.least_model(lows, x) for x in xs)
        if any(v is None for v in beh) or beh in seen:
            continue
        seen.add(beh)
        out.append((f"inv{len(out)}", [repr(t) for t in laws]))
    return out


def run(dom, out):
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (2 * 2 ** 30, 2 * 2 ** 30))
    loop3.set_dom(dom)
    fams = dev_families(dom)
    res = {}
    for seed in SEEDS:
        solved = {}
        for fam in fams:
            t0 = time.process_time()
            obs = Obs(dom, fam, seed)
            spec, status = None, None
            try:
                spec = fit_L2(obs)
                if spec is None and dom == "rel":
                    spec = fit_L1(obs)
                for f in (fit_L3, fit_L4x, fit_L4r):
                    if spec is None:
                        spec = f(obs)
            except MemoryError:
                spec, status = None, "UNKNOWN (memory 2 GiB)"
            res[f"{fam}|{seed}"] = {"spec": spec, "queries": obs.queries, "cpu": round(time.process_time() - t0, 2),
                                   "n_obs": len(obs.all), "status": status}
            if spec is not None:
                solved[fam] = spec
            print(seed, fam.ljust(26), spec["form"] if spec else None, res[f"{fam}|{seed}"]["cpu"], flush=True)
        # C1: concept reuse, iterated to a fixed point (concepts defined by concepts are concepts too)
        changed = True
        while changed:
            changed = False
            for fam in fams:
                if fam in solved:
                    continue
                t0 = time.process_time()
                obs = Obs(dom, fam, seed)
                try:
                    spec = fit_concept(obs, [(f2, s2) for f2, s2 in solved.items()])
                except MemoryError:
                    spec = None
                r = res[f"{fam}|{seed}"]
                r["cpu"] = round(r["cpu"] + time.process_time() - t0, 2); r["queries"] += obs.queries
                if spec is not None:
                    solved[fam] = spec; r["spec"] = spec; changed = True
                    print(seed, fam.ljust(26), "C1 via", spec["concept_family"], flush=True)
        # C2: concept invention (rel)
        if dom == "rel":
            for fam in fams:
                if fam in solved:
                    continue
                t0 = time.process_time()
                obs = Obs(dom, fam, seed)
                try:
                    inv = invent_concepts(obs)
                    spec = fit_concept(obs, inv, invented_laws=True)
                except MemoryError:
                    inv, spec = [], None
                r = res[f"{fam}|{seed}"]
                r["cpu"] = round(r["cpu"] + time.process_time() - t0, 2); r["queries"] += obs.queries
                r["n_invented_concepts"] = len(inv)
                if spec is not None:
                    solved[fam] = spec; r["spec"] = spec
                print(seed, fam.ljust(26), "C2", spec and spec["laws"], spec and spec["t"], flush=True)
    json.dump(res, open(out, "w"), indent=1, default=str)


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])
