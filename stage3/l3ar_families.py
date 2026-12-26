"""AR1 development families (evaluator side; never imported by a worker). Claude-made, NOT independent evaluation data.
Each lineage: gen1 T1 (L2 term; nat size 2-3, rel 3-4) whose gen1 evidence also admits a shorter term S1
(scope type: complete evidence at a small scale, nat 0..3 / rel n<=2; error type: 8 sparse points within nat 0..15 /
rel n 2-3; pre-run supplement of the AR1 contract);
gen2 T2 = t2(u, T1(u)); gen3 T3 = t3(u, T2(u)). Pre-run checks (enumeration over the substrate's own terms):
  T2, T3 need knowledge: no L2 term <= 3 fits their gen fit; T2 is not a C1 (<= 3) over S1; T3 is not a C1 (<= 3)
  over T1 or S1; T2 / T3 are C1 (size <= 2) over their parent by construction.
Label of a lineage: "scope" if S1 == T1 on every input within gen1's scale, "error" otherwise.
Usage: python3 l3ar_families.py  -> results/L3/ar1/families.json"""
import json, random, sys
import loop2, loop3, l3s5_axiom as X

OUT = "results/L3/ar1/families.json"
X.COMPOSE = True


def rel_rand(r, n):
    p = r.choice((0.15, 0.35, 0.6, 0.85))
    return (n, sum(1 << b for b in range(n * n) if r.random() < p))


def inputs(dom, kind, r):
    if dom == "rel":
        if kind == "fit1":
            return list(dict.fromkeys(rel_rand(r, r.choice((2, 3))) for _ in range(200)))[:16]
        if kind == "fit23":
            return list(dict.fromkeys(rel_rand(r, r.choice((2, 3, 4, 5))) for _ in range(200)))[:16]
        if kind == "within":
            return [(n, m) for n in range(1, 4) for m in range(1 << (n * n))]
        return [(n, m) for n in range(1, 4) for m in range(1 << (n * n))] + [rel_rand(r, r.choice((4, 5, 6))) for _ in range(64)]
    if kind == "fit1":
        return list(dict.fromkeys([0, 1, 2] + [r.randrange(3, 21) for _ in range(60)]))[:16]
    if kind == "fit23":
        return list(dict.fromkeys([0, 1, 2] + [r.randrange(3, 200) for _ in range(60)]))[:16]
    if kind == "within":
        return list(range(0, 21))
    return list(range(0, 256)) + [r.randrange(256, 100000) for _ in range(64)]


def rand_term(r, leaves, size, need="r"):
    U, B = list(loop2.UNARY), list(loop2.BINARY)

    def build(s):
        if s == 0:
            return r.choice(leaves)
        if s == 1 or r.random() < 0.45:
            return (r.choice(U), build(s - 1))
        a = r.randrange(0, s)
        return (r.choice(B), build(a), build(s - 1 - a))
    for _ in range(200):
        t = build(size)
        if need in repr(t) and tsize(t) == size:
            return t
    return None


def tsize(t):
    return 0 if isinstance(t, str) else 1 + sum(tsize(c) for c in t[1:])


def ev1(t, x):
    return X.ev_x(t, x)


def ev2(t, x, rv):
    return X.ev_xr(t, x, rv)


def vec(f, xs):
    try:
        return tuple(f(x) for x in xs)
    except Exception:
        return None


def fits_L2(xs, ys, k=3):
    return any(v == ys for _, _, v in X.enum_terms([("x", tuple(xs))], lambda t, i: ev1(t, xs[i]), k, cap=60000))


def fits_C1(xs, rs, ys, k=3):
    if rs is None or any(v is None for v in rs):
        return False
    return any(v == ys and "r" in repr(t) for t, _, v in X.enum_terms([("u", tuple(xs)), ("r", tuple(rs))],
                                                                      lambda t, i: ev2(t, xs[i], rs[i]), k, cap=60000))


def shortest_alt(xs, ys, kmax):
    for t, s, v in X.enum_terms([("x", tuple(xs))], lambda t, i: ev1(t, xs[i]), kmax, cap=60000):
        if v == ys and s >= 0:
            return t, s
    return None


def gen1_evidence(dom, want, r):
    """scope type: complete evidence at a small scale; error type: 8 sparse observations within a larger scale"""
    if dom == "rel":
        if want == "scope":
            w = [(n, m) for n in (1, 2) for m in range(1 << (n * n))]
            return w, w
        w = [(n, m) for n in range(1, 4) for m in range(1 << (n * n))]
        return list(dict.fromkeys(rel_rand(r, r.choice((2, 3))) for _ in range(100)))[:8], w
    if want == "scope":
        w = list(range(4))
        return w, w
    w = list(range(16))
    return list(dict.fromkeys([0, 1] + [r.randrange(2, 16) for _ in range(60)]))[:8], w


def lineage(dom, r, want):
    fit1, within = gen1_evidence(dom, want, r)
    fit2, fit3, hidden = inputs(dom, "fit23", r), inputs(dom, "fit23", r), inputs(dom, "hidden", r)
    s1 = r.choice((3, 4)) if dom == "rel" else r.choice((2, 3))
    T1 = rand_term(r, ["x"], s1, need="x")
    if T1 is None:
        return None
    f1 = lambda x: ev1(T1, x)
    y1 = vec(f1, fit1)
    if y1 is None or any(v is None for v in y1) or len(set(y1)) < 2:
        return None
    alt = shortest_alt(fit1, y1, min(3, s1 - 1))
    if alt is None:
        return None
    S1, _ = alt
    hs = [x for x in hidden if f1(x) is not None]
    if all(ev1(S1, x) == f1(x) for x in hs):
        return None                                               # S1 is T1 in effect
    label = "scope" if all(ev1(S1, x) == f1(x) for x in within) else "error"
    if label != want:
        return None
    t2 = rand_term(r, ["u", "r"], r.choice((1, 2)))
    if t2 is None:
        return None
    T2 = lambda x: (lambda v: None if v is None else ev2(t2, x, v))(f1(x))
    y2 = vec(T2, fit2)
    if y2 is None or any(v is None for v in y2) or len(set(y2)) < 3:
        return None
    if fits_L2(fit2, y2) or fits_C1(fit2, vec(lambda x: ev1(S1, x), fit2), y2):
        return None
    t3 = rand_term(r, ["u", "r"], r.choice((1, 2)))
    if t3 is None:
        return None
    T3 = lambda x: (lambda v: None if v is None else ev2(t3, x, v))(T2(x))
    y3 = vec(T3, fit3)
    if y3 is None or any(v is None for v in y3) or len(set(y3)) < 3:
        return None
    if fits_L2(fit3, y3) or fits_C1(fit3, vec(f1, fit3), y3) or fits_C1(fit3, vec(lambda x: ev1(S1, x), fit3), y3):
        return None
    defined = [x for x in hidden if T3(x) is not None and T2(x) is not None]
    if len(defined) < len(hidden) // 2:
        return None
    return {"label": label, "T1": repr(T1), "S1": repr(S1), "t2": repr(t2), "t3": repr(t3),
            "fit": {"1": fit1, "2": fit2, "3": fit3}, "within": within if dom == "nat" else "rel n<=%d" % max(n for n, _ in within)}


def main(only=None):
    out = {"seed": "AR1-dev-2026-12-13", "families": {}}
    for dom, fam in (("rel", "D1"), ("nat", "D2")):
        if only and fam != only:
            continue
        loop3.set_dom(dom)
        r = random.Random(f"AR1-dev-2026-12-13/{fam}")
        got, tries = {"scope": [], "error": []}, 0
        while (len(got["scope"]) < 6 or len(got["error"]) < 6) and tries < 30000:
            tries += 1
            want = "scope" if len(got["scope"]) < 6 and (len(got["error"]) >= 6 or tries % 2) else "error"
            try:
                L = lineage(dom, r, want)
            except (MemoryError, RecursionError):
                L = None
            if L:
                got[want].append(L); print(fam, want, L["T1"], "| S1", L["S1"], "| t2", L["t2"], "| t3", L["t3"], flush=True)
        out["families"][fam] = {"domain": dom, "tries": tries, "lineages": got["scope"] + got["error"]}
        print(fam, "tries", tries, {k: len(v) for k, v in got.items()}, flush=True)
    json.dump(out, open(OUT if not only else OUT.replace(".json", f"_{only}.json"), "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
