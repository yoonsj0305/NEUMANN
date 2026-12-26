"""AR37: one common constraint form for multi-valued preimages, acquired from the system's own operations.
A preimage f^-1(y) is represented as either (a) <= 2 generator values (AR35 form), or (b) an interval [lo, hi] of an order
the system derives from its own operations: a binary operation that is idempotent, commutative and associative on the
universe is a semilattice, and x <= z iff join(x, z) = z. The interval is the convex set {v | lo <= v <= hi}; lo and hi
are terms over (u = a, r = y) found by the existing synthesis. Nothing per operation or per domain is written by hand.
Before synthesis the sampled preimages are classified (cheap): small sets, intervals of an acquired order, or neither;
"neither" is recorded as not representable in these forms and no synthesis is run (acquisition search removed).
Exactness on the universe: for every sampled (a, y) the interval equals the preimage set. Beyond the universe: fresh
samples y = op(a, v) must have v in the interval, and random members of the interval must map to y (soundness)."""
import random, time, itertools
import loop2, loop3
import l3s5_axiom as X, l3invgen as G

K_TERM, CAP_SYN = 3, 40000


def orders(dom, seed="AR37", n=60):
    """binary operations that act as semilattice joins on a universe sample"""
    loop3.set_dom(dom)
    U = list(loop2.DOM["universe"]); r = random.Random(f"{seed}/orders/{dom}")
    S = r.sample(U, min(n, len(U))); out = []

    def F(f, a, b):
        try:
            return f(a, b)
        except Exception:
            return None
    for g, f in loop2.BINARY.items():
        # AR38 fix: a partial operation is judged on its domain of definition (pairs where it is defined);
        # AR37 required definedness everywhere, so a sample mixing sizes hid the rel orders (seed-dependent)
        idem = [F(f, a, a) == a for a in S if F(f, a, a) is not None]
        comm = [F(f, a, b) == F(f, b, a) for a in S for b in S[:20] if F(f, a, b) is not None]
        assoc = []
        for a in S[:12]:
            for b in S[:12]:
                for c in S[:12]:
                    ab, bc = F(f, a, b), F(f, b, c)
                    if ab is not None and bc is not None:
                        x1, x2 = F(f, ab, c), F(f, a, bc)
                        if x1 is not None and x2 is not None:
                            assoc.append(x1 == x2)
        if len(idem) >= 10 and len(comm) >= 10 and len(assoc) >= 10 and all(idem) and all(comm) and all(assoc):
            out.append(g)
    return out


def leq(join, x, z):
    try:
        w = loop2.BINARY[join](x, z)
        return w is not None and w == z
    except Exception:
        return False


def as_interval(join, P, U):
    """(lo, hi) if the set P equals the interval [lo, hi] of the order on U, else None"""
    lo = [p for p in P if all(leq(join, p, q) for q in P)]
    hi = [p for p in P if all(leq(join, q, p) for q in P)]
    if len(lo) != 1 or len(hi) != 1:
        return None
    lo, hi = lo[0], hi[0]
    Pset = set(P)
    for v in U:
        if (v in Pset) != (leq(join, lo, v) and leq(join, v, hi)):
            return None
    return lo, hi


BUDGET_HITS = [0]   # AR38: synthesis stopped by its budget -> UNKNOWN (never "not representable")


def _synth(A, Y, target):
    target = tuple(target)
    c0 = X.CAP_HITS[0]
    for t, s, vec in X.enum_terms([("u", tuple(A)), ("r", tuple(Y))], lambda t, i: X.ev_xr(t, A[i], Y[i]), K_TERM, cap=CAP_SYN):
        if vec == target:
            return t
    if X.CAP_HITS[0] != c0:
        BUDGET_HITS[0] += 1
    return None


def acquire(dom, seed="AR37", sample_a=24, sample_y=60, max_check=40):
    loop3.set_dom(dom)
    U = list(loop2.DOM["universe"]); r = random.Random(f"{seed}/{dom}")
    t0 = time.process_time()
    ords = orders(dom, seed)
    laws, log = {}, {}
    for op, side in [(op, "u") for op in loop2.UNARY] + [(op, s) for op in loop2.BINARY for s in ("right", "left")]:
        A, Y, P = [], [], []
        As = [None] if side == "u" else r.sample(U, min(sample_a, len(U)))
        for a in As:
            pre = {}
            for v in U:
                w = G._apply(op, side, a, v)
                if w is not None:
                    pre.setdefault(w, []).append(v)
            for y in r.sample(list(pre), min(sample_y, len(pre))):
                A.append(a if a is not None else y); Y.append(y); P.append(pre[y])
        rec = {"points": len(P), "max_size": max(len(p) for p in P) if P else 0, "orders": ords}
        if all(len(p) <= G.M for p in P):
            law, laws_set = None, None
            sub, slog, _ = None, None, None
            g_laws, g_log, _c = None, None, None
            # small sets: AR35 generator form (same synthesis)
            cand = None
            cs = []
            for t, vec in G._gen_terms(A, Y):
                if all(set(P[i]) <= {vec[i]} for i in range(len(P))):
                    cand = [t]; break
                if any(vec[i] in P[i] for i in range(len(P))):
                    cs.append((t, vec))
                if len(cs) > 3000:
                    break
            if cand is None:                                   # two generators (AR35 form)
                for j, (t1, v1) in enumerate(cs):
                    for t2, v2 in cs[j + 1:]:
                        if all(set(P[i]) <= {v1[i], v2[i]} for i in range(len(P))):
                            cand = [t1, t2]; break
                    if cand:
                        break
            rec["form"] = "set"; rec["law"] = repr(cand)
            if cand:
                rec["verified"] = G.verify(dom, op, side, cand, seed)
                if rec["verified"]["miss"] == 0:
                    laws[(op, side)] = {"form": "set", "gens": cand}
        else:
            done = False
            for j in ords:
                big = [i for i in range(len(P)) if len(P[i]) > 1][:max_check]
                ivs = [as_interval(j, P[i], U) for i in range(len(P))] if all(as_interval(j, P[i], U) for i in big) else None
                if not ivs or any(iv is None for iv in ivs):
                    continue
                lo = _synth(A, Y, [iv[0] for iv in ivs]); hi = _synth(A, Y, [iv[1] for iv in ivs]) if lo is not None else None
                rec.update(form="interval", order=j, lo=repr(lo), hi=repr(hi))
                if lo is not None and hi is not None:
                    law = {"form": "interval", "order": j, "lo": lo, "hi": hi}
                    rec["verified"] = verify_interval(dom, op, side, law, seed)
                    if rec["verified"]["miss"] == 0 and rec["verified"]["unsound"] == 0:
                        laws[(op, side)] = law
                done = True
                break
            if not done:
                rec["form"] = "not representable (no synthesis)"
        rec["budget_hits_cum"] = BUDGET_HITS[0]
        rec["cpu_cum"] = round(time.process_time() - t0, 3)
        log[f"{op}/{side}"] = rec
    return laws, log, round(time.process_time() - t0, 3), ords


def interval_of(law, a, y):
    lo = X.ev_xr(law["lo"], a, y); hi = X.ev_xr(law["hi"], a, y)
    return None if lo is None or hi is None else (lo, hi)


def member(law, iv, v):
    return leq(law["order"], iv[0], v) and leq(law["order"], v, iv[1])


def verify_interval(dom, op, side, law, seed, n=300):
    r = random.Random(f"{seed}/verify/{dom}/{op}/{side}")
    miss = unsound = tried = 0
    for _ in range(n):
        a, v = G._big(dom, r), G._big(dom, r)
        if dom == "rel":
            v = (a[0], r.getrandbits(a[0] * a[0]))
        y = G._apply(op, side, a, v)
        if y is None:
            continue
        tried += 1
        iv = interval_of(law, y if side == "u" else a, y)        # unary laws read u = y (as in acquisition)
        if iv is None or not member(law, iv, v):
            miss += 1; continue
        if dom == "rel":                               # a random member of the interval must map to y (soundness)
            lo, hi = iv
            free = hi[1] & ~lo[1]
            w = (lo[0], lo[1] | (free & r.getrandbits(lo[0] * lo[0])))
            if G._apply(op, side, a, w) != y:
                unsound += 1
    return {"tried": tried, "miss": miss, "unsound": unsound}
