"""AR35: preimage knowledge acquired by the discovery engine for any domain with a finite verified universe.
A preimage f^-1(y) = {v | f(v) = y} is represented by generator laws g_1(a, y), ..., g_m(a, y) (m <= 2), terms over the
known argument u = a and the target r = y found by the existing synthesis (X.enum_terms, one term per value vector);
the candidate values are filtered by executing the operation forward, so a law can miss values but never return a wrong
one. Acquisition: the operation's graph is tabulated by execution on the universe (the preimage sets are exact there);
generators must cover every sampled preimage of size <= m (larger preimages are recorded and left to the caller as
undecided). Verification on new, larger structures: y = op(a, v) for fresh a, v outside the acquisition sample; v must
be among the filtered generator values. No operation- or domain-specific formula anywhere."""
import random, time
import loop2, loop3
import l3s5_axiom as X

M, K_TERM, CAP_SYN, N_A, N_Y = 2, 3, 40000, 24, 60


def _apply(op, side, a, v):
    try:
        if side == "u":
            return loop2.UNARY[op](v)
        return loop2.BINARY[op](a, v) if side == "right" else loop2.BINARY[op](v, a)
    except Exception:
        return None


def _gen_terms(A, Y, k=K_TERM):
    for t, s, vec in X.enum_terms([("u", tuple(A)), ("r", tuple(Y))], lambda t, i: X.ev_xr(t, A[i], Y[i]), k, cap=CAP_SYN):
        yield t, vec


def acquire(dom, seed="AR35", sample_a=N_A, sample_y=N_Y):
    loop3.set_dom(dom)
    U = list(loop2.DOM["universe"])
    r = random.Random(f"{seed}/{dom}")
    t0 = time.process_time()
    laws, log = {}, {}
    jobs = [(op, "u") for op in loop2.UNARY] + [(op, s) for op in loop2.BINARY for s in ("right", "left")]
    for op, side in jobs:
        A, Y, P = [], [], []
        As = [None] if side == "u" else r.sample(U, min(sample_a, len(U)))
        for a in As:
            pre = {}
            for v in U:
                w = _apply(op, side, a, v)
                if w is not None:
                    pre.setdefault(w, []).append(v)
            ys = list(pre)
            for y in r.sample(ys, min(sample_y, len(ys))):
                A.append(a if a is not None else y); Y.append(y); P.append(frozenset(pre[y]))
        small = [i for i in range(len(P)) if len(P[i]) <= M]
        rec = {"points": len(P), "small": len(small), "large": len(P) - len(small)}
        cands = []
        for t, vec in _gen_terms(A, Y):
            hit = frozenset(i for i in small if vec[i] in P[i])
            if hit:
                cands.append((t, vec, hit))
            if len(cands) > 3000:
                break
        need = set(small)
        law = None
        for t, vec, hit in cands:                        # one generator covering every small preimage
            if all(P[i] <= {vec[i]} for i in small):
                law = [t]; break
        if law is None:
            for j, (t1, v1, h1) in enumerate(cands):     # two generators
                for t2, v2, h2 in cands[j + 1:]:
                    if all(P[i] <= {v1[i], v2[i]} for i in small):
                        law = [t1, t2]; break
                if law:
                    break
        rec["law"] = repr(law)
        if law is not None:
            rec["verified"] = verify(dom, op, side, law, seed)
            if rec["verified"]["miss"] == 0:
                laws[(op, side)] = law
        rec["cpu_cum"] = round(time.process_time() - t0, 3)
        log[f"{op}/{side}"] = rec
    return laws, log, round(time.process_time() - t0, 3)


def candidates(law, op, side, a, y):
    """filtered preimage values given by the generator law (a subset of the true preimage)"""
    out = []
    for g in law:
        v = X.ev_xr(g, a if side != "u" else y, y)
        if v is not None and v not in out and _apply(op, side, a, v) == y:
            out.append(v)
    return out


def _big(dom, r):
    if dom == "rel":
        n = r.randrange(4, 7); return (n, r.getrandbits(n * n))
    if dom == "list":
        return tuple(r.randrange(0, 4) for _ in range(r.randrange(8, 21)))
    return r.randrange(0, 100000)


def verify(dom, op, side, law, seed, n=300):
    """new structures beyond the universe: rel n = 4..6, lists of length 8..20, nat up to 100,000"""
    r = random.Random(f"{seed}/verify/{dom}/{op}/{side}")
    miss = tried = 0
    for _ in range(n):
        a, v = _big(dom, r), _big(dom, r)
        if dom == "rel" and side != "u":
            v = (a[0], r.getrandbits(a[0] * a[0]))
        y = _apply(op, side, a, v)
        if y is None:
            continue
        tried += 1
        if v not in candidates(law, op, side, a, y):
            miss += 1
    return {"tried": tried, "miss": miss}
