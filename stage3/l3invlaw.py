"""AR34: preimage relations acquired as laws by the existing discovery engine (no per-operation formula).
For each operation and side the system tabulates its own graph on a small range (executing the operation), and for every
target y (and known argument a) records the preimage set's least element, greatest element and whether it is unbounded.
The existing term synthesis (X.enum_terms over leaves u = a, r = y; smallest term per value vector) is asked for
three laws: lo(a, y), hi(a, y) (on bounded points) and unb(a, y) in {0, 1}. A preimage is then the interval [lo, hi]
filtered by executing the operation forward (so a law can only miss values, never produce a wrong one), or
[lo, infinity) when unb = 1 (not enumerable: the caller treats it as undecided). Laws are checked on a larger range
with fresh samples; a law that fails is not kept (the caller falls back to the tabulated computation).
Pure data: {(op, side): {"lo": term, "hi": term, "unb": term, "verified": {...}}}."""
import json, random, time
import loop2, loop3
import l3s5_axiom as X

N_SMALL, M_SCAN, K_TERM, W_MAX, CAP_SYN = 32, 300, 3, 64, 40000


def _graph_pre(f, y_vals, M):
    pre = {}
    for v in range(M):
        try:
            w = f(v)
        except Exception:
            w = None
        if w is not None and w in y_vals:
            pre.setdefault(w, []).append(v)
    return pre


def _synth(A, Y, target, k=K_TERM):
    """smallest term over (u, r) whose value vector equals target (None if none up to size k)"""
    target = tuple(target)
    if not target:
        return None
    for t, s, v in X.enum_terms([("u", tuple(A)), ("r", tuple(Y))], lambda t, i: X.ev_xr(t, A[i], Y[i]), k, cap=CAP_SYN):
        if v == target:
            return t
    return None


def acquire(dom="nat", seed="AR34"):
    loop3.set_dom(dom)
    t0 = time.process_time()
    laws, log = {}, {}
    jobs = [((op, "u"), None) for op in loop2.UNARY]
    jobs += [((op, side), None) for op in loop2.BINARY for side in ("right", "left")]
    for (op, side), _ in jobs:
        A, Y, lo, hi, unb, Ab, Yb, hib = [], [], [], [], [], [], [], []
        avals = [0] if side == "u" else list(range(N_SMALL))
        for a in avals:
            if side == "u":
                f = loop2.UNARY[op]
            elif side == "right":
                f = (lambda v, a=a, g=loop2.BINARY[op]: g(a, v))
            else:
                f = (lambda v, a=a, g=loop2.BINARY[op]: g(v, a))
            pre = _graph_pre(f, set(range(N_SMALL)), M_SCAN)
            for y in range(N_SMALL):
                p = pre.get(y)
                if not p:
                    continue
                u_ = 1 if max(p) >= M_SCAN - 1 else 0
                A.append(a); Y.append(y); lo.append(min(p)); unb.append(u_)
                if not u_:
                    Ab.append(a); Yb.append(y); hib.append(max(p))
        rec = {"points": len(A), "bounded": len(Ab)}
        L = _synth(A, Y, lo)
        H = _synth(Ab, Yb, hib) if Ab else None
        U = _synth(A, Y, unb) if any(unb) else "zero"
        rec.update(lo=repr(L), hi=repr(H), unb=repr(U))
        if L is not None and (H is not None or not Ab) and U is not None:
            law = {"lo": L, "hi": H, "unb": U}
            rec["verified"] = verify(op, side, law, seed)
            if rec["verified"]["miss"] == 0:          # wide intervals are a use-time matter (caller falls back)
                laws[(op, side)] = law
        rec["cpu_cum"] = round(time.process_time() - t0, 3)
        log[f"{op}/{side}"] = rec
    return laws, log, round(time.process_time() - t0, 3)


def _ev(t, a, y):
    if t == "zero":
        return 0
    return X.ev_xr(t, a, y)


def preimage_interval(law, a, y):
    """(lo, hi) or (lo, None) for unbounded; None if the law gives no value"""
    lo = _ev(law["lo"], a, y)
    if lo is None:
        return None
    if law["unb"] != "zero" and _ev(law["unb"], a, y):
        return (lo, None)
    hi = _ev(law["hi"], a, y) if law["hi"] is not None else None
    return None if hi is None else (lo, hi)


def verify(op, side, law, seed, n=400, big=100000):
    """fresh samples on a large range: y = op(a, v) for random a, v; the law's interval must contain v (completeness
    for a known member) and be at most W_MAX wide when bounded"""
    r = random.Random(f"{seed}/{op}/{side}")
    bad = wide = 0
    for _ in range(n):
        a, v = r.randrange(0, big), r.randrange(0, big)
        try:
            y = loop2.UNARY[op](v) if side == "u" else (loop2.BINARY[op](a, v) if side == "right" else loop2.BINARY[op](v, a))
        except Exception:
            continue
        if y is None:
            continue
        iv = preimage_interval(law, a, y)
        if iv is None:
            bad += 1; continue
        lo, hi = iv
        if v < lo or (hi is not None and v > hi):
            bad += 1
        if hi is not None and hi - lo > W_MAX:
            wide += 1
    return {"samples": n, "range": big, "miss": bad, "wide": wide, "ok": bad == 0 and wide == 0}


if __name__ == "__main__":
    laws, log, cpu = acquire()
    print("cpu", cpu)
    for k, v in log.items():
        print(k, v)
