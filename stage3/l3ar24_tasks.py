"""AR24 independent rel task set R24 (seed "AR24-R"; contract results/L3/L3_AR24_CONTRACT.md). Targets are written
directly in set semantics (not generated through l3facts.FactLaw or the search language). Types: A inside FACT's
representation, B outside FACT but expressible with conv/comp/ident/union/inter/compose, C hard for the current language.
Fit: 8 relations at n = 2-3; hidden: 60 at n = 2-8 (density 0.3). Generations 2/3 alternate."""
import random


def S(x):
    n, m = x
    return n, {(k // n, k % n) for k in range(n * n) if m >> k & 1}


def B(n, ps):
    return (n, sum(1 << (i * n + j) for i, j in set(ps)))


def _tc(n, p):
    c = set(p)
    while True:
        nw = c | {(i, l) for i, j in c for k, l in c if j == k}
        if nw == c:
            return c
        c = nw


def defs():
    I = lambda n: {(i, i) for i in range(n)}
    full = lambda n: {(i, j) for i in range(n) for j in range(n)}
    A = [("conv", lambda n, p: {(j, i) for i, j in p}),
         ("sym-closure", lambda n, p: p | {(j, i) for i, j in p}),
         ("diag-restrict", lambda n, p: p & I(n)),
         ("off-diag", lambda n, p: p - I(n)),
         ("row-fill", lambda n, p: {(i, k) for i, _ in p for k in range(n)}),
         ("dom-diag", lambda n, p: {(i, i) for i, _ in p}),
         ("ran-diag", lambda n, p: {(j, j) for _, j in p}),
         ("conv-off", lambda n, p: {(j, i) for i, j in p if i != j})]
    Bt = [("comp", lambda n, p: full(n) - p),
          ("sym-interior", lambda n, p: {(i, j) for i, j in p if (j, i) in p}),
          ("square", lambda n, p: {(i, l) for i, j in p for k, l in p if j == k}),
          ("refl-closure", lambda n, p: p | I(n)),
          ("comp-conv", lambda n, p: full(n) - {(j, i) for i, j in p}),
          ("x-convx", lambda n, p: {(i, k) for i, j in p for k, l in p if j == l})]
    C = [("upper", lambda n, p: {(i, j) for i, j in p if i < j}),
         ("parity", lambda n, p: p if len(p) % 2 == 0 else set()),
         ("outdeg2", lambda n, p: {(i, i) for i in range(n) if sum(1 for a, _ in p if a == i) >= 2}),
         ("trans-closure", lambda n, p: _tc(n, p))]
    return [("A", *a) for a in A] + [("B", *b) for b in Bt] + [("C", *c) for c in C]


def _rand(r, n, d=0.3):
    return (n, sum(1 << k for k in range(n * n) if r.random() < d))


def tasks(T, seed="AR24-R"):
    out = []
    for i, (typ, name, g) in enumerate(defs()):
        f = (lambda g: (lambda x: None if not (isinstance(x, tuple) and len(x) == 2 and isinstance(x[0], int) and x[0] >= 1)
                        else B(x[0], g(*S(x)))))(g)
        rf, rh = random.Random(f"{seed}-fit/{i}"), random.Random(f"{seed}-hidden/{i}")
        fit_x = [_rand(rf, rf.choice((2, 3))) for _ in range(8)]
        hid = [_rand(rh, rh.randrange(2, 9)) for _ in range(60)]
        fit = [(x, f(x)) for x in fit_x]
        out.append(T(f"R24-{i}-{typ}-{name}", "rel", 2 + (i % 2), f, fit=lambda fit=fit: fit,
                     hidden=lambda ex, hid=hid: [x for x in hid if x not in ex], meta={"kind": typ, "desc": name}))
    return out
