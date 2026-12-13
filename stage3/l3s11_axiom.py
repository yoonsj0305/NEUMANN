"""L3-SR11 (contract results/L3/L3_SR11_CONTRACT.md, d1d1e440): knowledge-conditioned discovery. Acquired laws are
hypothesis families C1[G] in the same space as the operator families; all sized families are searched together by
size level in order of description length (uniform-cost over L(T)); atomic families run by lower bound. Same law
language, encoding, compression condition, counterexample points and caps as SR9."""
import math, time
import loop2
import l3s5_axiom as X, l3s7_axiom as S7, l3s8_axiom as E8


def _cegis_terms(obs, leaves_of, init, expand, make_spec, k, stats):
    """smallest term of size <= k over leaves_of(Q) matching the target on Q and then on all observations"""
    def solve_on(Q):
        ys = [obs.y(q) for q in Q]
        leaves = leaves_of(Q)
        if leaves is None:
            return
        n = len(Q)
        ev = lambda t, i: X.ev_xr(t, Q[i], leaves[1][1][i]) if len(leaves) > 1 else X.ev_x(t, Q[i])
        for t, s, v in X.enum_terms(leaves, ev, k):
            if list(v) == ys and t not in ("u", "x"):
                yield make_spec(t, s)
            elif list(v) == ys and len(leaves) == 1:
                yield make_spec(t, s)
    return E8.cegis(init, solve_on, obs, expand, stats)


class Sized:
    def __init__(self, name, base, kmax, fit):
        self.name, self.base, self.kmax, self.fit, self.done = name, base, kmax, fit, False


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
                            lambda t, s: {"form": "L2", "t": X._r(t), "size": s}, k, st)
    if operators:
        sized.append(Sized("L2", S7.TAG, 4, fit_L2))
    # L3 over progressive h
    for h in (prog if operators else []):
        hf = loop2.UNARY[h]
        if not X.converging(hf, [x for x, _ in obs.all]) or all(hf(x) == x for x in xs):
            continue
        pts, _ = X.chain_points(hf, xs)
        if not pts:
            continue
        base = E8.base_of(hf, obs)
        bb = sum(S7.vbits(X._lit(k)) + S7.vbits(S7._tup(v)) for k, v in base)

        def fit_L3(k, st, hf=hf, h=h, pts=pts, base=base):
            def leaves_of(Q):
                rs = [obs.y(hf(u)) for u in Q]
                if any(r is None for r in rs) or any(obs.y(u) is None for u in Q):
                    return None
                return [("u", tuple(Q)), ("r", tuple(rs))]
            return _cegis_terms(obs, leaves_of, E8.spread(pts, E8.NQ), lambda x: E8.chain(hf, x),
                                lambda t, s: {"form": "L3", "h": h, "t": X._r(t), "size": s, "base": base}, k, st)
        sized.append(Sized(f"L3[{h}]", S7.TAG + hb + bb, 4, fit_L3))
        atomic.append((S7.TAG + hb + bb + 4 * node, f"L4r[{h}]", lambda st, h=h: E8.fit_rec(obs, "L4r", h, False, st)))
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
            return _cegis_terms(obs, leaves_of, E8.spread(xs, E8.NQ), lambda x: [x],
                                lambda t, s: {"form": "C1", "concept_family": key, "concept": cs, "t": X._r(t), "size": s}, k, st)
        sized.append(Sized(f"C1[{key}]", S7.TAG + math.log2(nlib), 3, fit_C1))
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
        if spec is not None and l < bestL:
            best, bestL = spec, l

    ran = set()
    for s in range(0, 5):
        frontier = S7.TAG + (s + 1) * node                # cheapest cost reachable at this level
        for lb, name, run in atomic:                         # atomic families whose bound is now reached
            if name not in ran and lb <= frontier and lb < bestL:
                ran.add(name); t0 = time.process_time()
                try:
                    consider(run(stats), name, t0)
                except MemoryError:
                    stats["memory_errors"] = stats.get("memory_errors", 0) + 1
        for f in sized:
            if f.done or s > f.kmax or f.base + (s + 1) * node >= bestL:
                continue
            t0 = time.process_time()
            try:
                spec = f.fit(s, stats)
            except MemoryError:
                stats["memory_errors"] = stats.get("memory_errors", 0) + 1; f.done = True; continue
            if spec is not None:
                f.done = True
                consider(spec, f.name, t0)
        if all(f.done or s + 1 > f.kmax or f.base + (s + 2) * node >= bestL for f in sized) and \
                all(name in ran or lb >= bestL for lb, name, _ in atomic):
            break
    for lb, name, run in atomic:                             # bounds above the last level
        if name not in ran and lb < bestL:
            ran.add(name); t0 = time.process_time()
            try:
                consider(run(stats), name, t0)
            except MemoryError:
                stats["memory_errors"] = stats.get("memory_errors", 0) + 1
    return best, log
