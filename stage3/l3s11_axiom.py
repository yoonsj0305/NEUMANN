"""L3-SR11 (contract results/L3/L3_SR11_CONTRACT.md, d1d1e440): knowledge-conditioned discovery. Acquired laws are
hypothesis families C1[G] in the same space as the operator families; all sized families are searched together by
size level in order of description length (uniform-cost over L(T)); atomic families run by lower bound. Same law
language, encoding, compression condition, counterexample points and caps as SR9."""
import json, math, time
import loop2
import l3s5_axiom as X, l3s7_axiom as S7, l3s8_axiom as E8


def _cegis_terms(obs, leaves_of, init, expand, make_spec, k, stats, scope_leaves=None):
    """smallest term of size <= k over leaves_of(Q) matching the target on Q and then on all observations.
    AR3 c (C-S): with S7.SCOPE_PTS set and a label-free family (scope_leaves given), terms are kept apart by their values
    on Q + S, so terms that fit Q but differ on the verification points S are separate candidates."""
    def solve_on(Q):
        ys = [obs.y(q) for q in Q]
        leaves = leaves_of(Q)
        if leaves is None:
            return
        n = len(Q)
        P = list(Q)
        S = S7.SCOPE_PTS if scope_leaves is not None else None
        if S:
            extra = scope_leaves(S)
            leaves = [(nm, tuple(v) + tuple(e)) for (nm, v), e in zip(leaves, extra)]
            P = P + list(S)
        ev = lambda t, i: X.ev_xr(t, P[i], leaves[1][1][i]) if len(leaves) > 1 else X.ev_x(t, P[i])
        for t, s, v in X.matches(leaves, ev, k, ys):
            if t not in ("u", "x"):
                yield make_spec(t, s)
            elif len(leaves) == 1:
                yield make_spec(t, s)
    return E8.cegis(init, solve_on, obs, expand, stats)


class Sized:
    def __init__(self, name, base, kmax, fit, key=None, pure=True):
        self.name, self.base, self.kmax, self.fit, self.done = name, base, kmax, fit, False
        self.key, self.pure = key or name, pure        # AR3: level identity; pure = makes no queries


# AR3 b: exact monotone reuse of empty levels. Within a task the observations only grow, so a level (family, size)
# where no candidate fits observations O, with a complete enumeration (no cap / cut / denied query / condition test),
# has none under any O' >= O. REUSE[(obs token, level)] = True marks such levels; None = reuse off.
REUSE = None
# AR4 B: collecting pass. COLLECT (a list) receives the first fitting law of every family below L(D) (no pruning at the
# best so far); SKIP = family names left to the exact semantic-space fragments; DEADLINE = process time to stop at.
COLLECT, SKIP, DEADLINE = None, set(), None
ONLY = None             # AR4 B (targeted re-search): run only these family names (None = all)
DEADLINE_HIT = [False]
# AR8 C (chain_gate): recursion-chain labels are observed only while the chain family's description-length lower bound is
# below the shortest explanation found so far in this task (CHAIN_GATE = its length from the exact fragments, None = off).
CHAIN_GATE = None
CHAIN_VIRTUAL = None    # AR8 C (C8V): predictor of the shortest explanation in hand; chain labels not observed yet are
                        # taken from it (no query). The recursive law built on them is kept only if it fits every real label.
GATE_ALL = False        # AR8 D (D8G): the same bound for every search family (L1, L4x, ...), not only the chain families
GATED = [0]


class VObs:
    """the observations, with unobserved labels predicted by the explanation in hand instead of asked"""
    def __init__(self, obs, pred):
        self._o, self._p = obs, pred

    def __getattr__(self, k):
        return getattr(self._o, k)

    def y(self, p):
        if p in self._o.known:
            return self._o.known[p]
        try:
            return self._p(p)
        except Exception:
            return None


def _gated(lb, nlib):
    if CHAIN_GATE is None:
        return False
    cur = min([CHAIN_GATE] + [S7.LT(sp, max(2, nlib)) for sp in (COLLECT or [])])
    if lb >= cur:
        GATED[0] += 1
        return True
    return False


def _late():
    if DEADLINE is not None and time.process_time() > DEADLINE:
        DEADLINE_HIT[0] = True
        return True
    return False


SHADOW = {}             # the same marks, always kept: measures the restart cost even when REUSE is off
LEVELLOG = None         # list of [name, k, found, cpu, complete, redundant, skipped] or None
_TOK = [0]


def _tok(obs):
    t = getattr(obs, "_ar3_tok", None)
    if t is None:
        _TOK[0] += 1; t = obs._ar3_tok = _TOK[0]
    return t


def _counters(obs):
    return (X.CAP_HITS[0], E8.CUT[0], S7.EXCL_HITS[0], getattr(obs, "denied", 0))


def run_level(obs, key, k, pure, fn, name):
    lk = (_tok(obs), key, k)
    redundant = lk in SHADOW
    if REUSE is not None and pure and lk in REUSE:
        if LEVELLOG is not None:
            LEVELLOG.append([name, k, False, 0.0, True, True, True])
        return None
    c0, t0 = _counters(obs), time.process_time()
    spec = fn()
    complete = _counters(obs) == c0
    if spec is None and complete:
        SHADOW[lk] = pure
        if REUSE is not None and pure:
            REUSE[lk] = True
    if LEVELLOG is not None:
        LEVELLOG.append([name, k, spec is not None, round(time.process_time() - t0, 4), complete, redundant, False])
    return spec


def stage1(obs, dom, library, stats, operators=True, init=None, nlib=None):
    """library: [(key, spec)] acquired laws usable as concepts. Returns (spec, log).
    operators=False searches only the knowledge families (SR12 deferred tier); init = (spec, L) known best;
    nlib = size of the whole library for the choice cost (defaults to len(library))."""
    node = S7.tbits("x")
    hb = math.log2(len(loop2.UNARY))
    LD = S7.LD(obs)
    xs = [x for x, _ in obs.fit]
    dyn = S7.dynamics([x for x, _ in obs.all])
    prog = [h for h in loop2.UNARY if dyn[h] == "progressive"]
    sized, atomic, log = [], [], []
    # L2 over x
    def fit_L2(k, st):
        return _cegis_terms(obs, lambda Q: [("x", tuple(Q))], E8.spread(xs, E8.NQ), lambda x: [x],
                            lambda t, s: {"form": "L2", "t": X._r(t), "size": s}, k, st, scope_leaves=lambda S: [S])
    if operators:
        sized.append(Sized("L2", S7.TAG, 4, fit_L2))
    # L3 over progressive h
    vo = VObs(obs, CHAIN_VIRTUAL) if CHAIN_VIRTUAL is not None else obs
    for h in (prog if operators else []):
        hf = loop2.UNARY[h]
        if not X.converging(hf, [x for x, _ in obs.all]) or all(hf(x) == x for x in xs):
            continue
        pts, _ = X.chain_points(hf, xs)
        if not pts:
            continue
        if CHAIN_GATE is None:
            base = E8.base_of(hf, obs)
            bb = sum(S7.vbits(X._lit(k)) + S7.vbits(S7._tup(v)) for k, v in base)
        else:                                   # AR8 C: base labels not asked yet; their bits count 0 (a lower bound)
            base = None
            bb = sum(S7.vbits(b) + (S7.vbits(S7._tup(obs.known[b])) if obs.known.get(b) is not None else 0)
                     for b in X._all_bases(hf, obs))

        def fit_L3(k, st, hf=hf, h=h, pts=pts, base=base):
            if base is None:
                base = E8.base_of(hf, vo)
            def leaves_of(Q):
                rs = [vo.y(hf(u)) for u in Q]
                if any(r is None for r in rs) or any(vo.y(u) is None for u in Q):
                    return None
                return [("u", tuple(Q)), ("r", tuple(rs))]
            return _cegis_terms(vo, leaves_of, E8.spread(pts, E8.NQ), lambda x: E8.chain(hf, x),
                                lambda t, s: {"form": "L3", "h": h, "t": X._r(t), "size": s, "base": base}, k, st)
        sized.append(Sized(f"L3[{h}]", S7.TAG + hb + bb, 4, fit_L3, key=(f"L3[{h}]", repr(base)), pure=False))
        atomic.append((S7.TAG + hb + bb + 4 * node, f"L4r[{h}]", lambda st, h=h: E8.fit_rec(vo, "L4r", h, False, st)))
    # acquired laws as concepts
    nlib = max(2, nlib if nlib is not None else len(library))
    for key, cs in library:
        z = S7.predictor(cs)                 # AR2 fix: K2/K4 knowledge is usable as a concept (X.predictor lacks K forms)

        def fit_C1(k, st, key=key, cs=cs, z=z):
            def leaves_of(Q):
                try:
                    zs = [z(q) for q in Q]
                except Exception:
                    return None
                if any(v is None for v in zs):
                    return None
                return [("u", tuple(Q)), ("r", tuple(zs))]
            def scope_of(S):
                zs = []
                for q in S:
                    try:
                        zs.append(z(q))
                    except Exception:
                        zs.append(None)
                return [S, zs]
            return _cegis_terms(obs, leaves_of, E8.spread(xs, E8.NQ), lambda x: [x],
                                lambda t, s: {"form": "C1", "concept_family": key, "concept": cs, "t": X._r(t), "size": s}, k, st,
                                scope_leaves=scope_of)
        sized.append(Sized(f"C1[{key}]", S7.TAG + math.log2(nlib), 3, fit_C1, key=("C1", key, json.dumps(cs, sort_keys=True, default=str))))
    if operators:
        atomic.append((S7.TAG + 4 * node, "L4x", lambda st: E8.fit_direct(obs, "L4x", False, st)))
    if dom == "rel" and operators:                                         # L1 by axiom size: a system first found at level k
        def fit_L1(k, st):                                    # contains a size-k axiom, so L(T) >= TAG+1+(k+1) nodes
            if k < 1:
                return None
            sysd = X.A.axiomatize(obs.all, X.A.terms(k))
            if sysd["kind"] is None:
                return None
            sp = {"form": "L1", "kind": sysd["kind"], "axioms": sysd["axioms"], "necessary": sysd["necessary"]}
            return None if S7.excluded(sp) else sp           # AR2: next level may give a different system
        sized.append(Sized("L1", S7.TAG + 1, X.A.MAXSIZE, fit_L1))
    atomic.sort(key=lambda a: a[0])
    sized.sort(key=lambda f: f.base)

    best, bestL = (None, LD) if init is None or init[0] is None else init

    def consider(spec, name, t0):
        nonlocal best, bestL
        if spec is not None and S7.excluded(spec):
            spec = None
        l = S7.LT(spec, nlib) if spec else None
        log.append([name, round(l, 1) if l else None, round(time.process_time() - t0, 2)])
        if spec is not None and COLLECT is not None:
            if l < LD:
                COLLECT.append(spec)
            return
        if spec is not None and l < bestL:
            best, bestL = spec, l

    ran = set()
    for s in range(0, 5):
        frontier = S7.TAG + (s + 1) * node                # cheapest cost reachable at this level
        if _late():
            break
        for lb, name, run in atomic:                         # atomic families whose bound is now reached
            if name.split("[")[0] in SKIP or (ONLY is not None and name not in ONLY) or _late():
                continue
            if name not in ran and lb <= frontier and lb < bestL:
                if (name.startswith("L4r") or GATE_ALL) and _gated(lb, nlib):
                    ran.add(name); continue
                ran.add(name); t0 = time.process_time()
                try:
                    consider(run_level(obs, name, 0, name == "L4x", lambda: run(stats), name), name, t0)
                except MemoryError:
                    stats["memory_errors"] = stats.get("memory_errors", 0) + 1
        for f in sized:
            if f.done or s > f.kmax or f.base + (s + 1) * node >= bestL or f.name.split("[")[0] in SKIP or \
                    (ONLY is not None and f.name not in ONLY) or _late():
                continue
            if (not f.pure or GATE_ALL) and _gated(f.base + (s + 1) * node, nlib):
                f.done = True; continue                # AR8 C: this structure can no longer be the shortest explanation
            t0 = time.process_time()
            try:
                spec = run_level(obs, f.key, s, f.pure, lambda: f.fit(s, stats), f.name)
            except MemoryError:
                stats["memory_errors"] = stats.get("memory_errors", 0) + 1; f.done = True; continue
            if spec is not None:
                f.done = True
                consider(spec, f.name, t0)
        if all(f.done or s + 1 > f.kmax or f.base + (s + 2) * node >= bestL for f in sized) and \
                all(name in ran or lb >= bestL for lb, name, _ in atomic):
            break
    for lb, name, run in atomic:                             # bounds above the last level
        if name.split("[")[0] in SKIP or (ONLY is not None and name not in ONLY) or _late():
            continue
        if name not in ran and lb < bestL:
            if (name.startswith("L4r") or GATE_ALL) and _gated(lb, nlib):
                ran.add(name); continue
            ran.add(name); t0 = time.process_time()
            try:
                consider(run_level(obs, name, 0, name == "L4x", lambda: run(stats), name), name, t0)
            except MemoryError:
                stats["memory_errors"] = stats.get("memory_errors", 0) + 1
    return best, log
