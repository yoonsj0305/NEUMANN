"""AR26 independent rel lineages L26 (seed "AR26-L"; contract results/L3/L3_AR26_CONTRACT.md). Generation 1 is a
function in FACT's class written in set semantics; generation g+1 = h(x, f_g(x)) with h a small relation-algebra term over
the input u = x and the previous generation's output r (the C1 shape), drawn without replacement per lineage.
Fit 8 relations at n = 2-3; hidden 60 at n = 2-6 (density 0.3). Query cap 16 in every generation."""
import random
import l3ar24_tasks as R

I = lambda n: {(i, i) for i in range(n)}
full = lambda n: {(i, j) for i in range(n) for j in range(n)}
conv = lambda p: {(j, i) for i, j in p}
comp_ = lambda n, p: full(n) - p
compose = lambda p, q: {(i, l) for i, j in p for k, l in q if j == k}

G1 = [("conv", lambda n, p: conv(p)),
      ("sym", lambda n, p: p | conv(p)),
      ("rowfill", lambda n, p: {(i, k) for i, _ in p for k in range(n)}),
      ("colfill", lambda n, p: {(k, j) for _, j in p for k in range(n)}),
      ("domdiag", lambda n, p: {(i, i) for i, _ in p}),
      ("randiag", lambda n, p: {(j, j) for _, j in p}),
      ("convoff", lambda n, p: {(j, i) for i, j in p if i != j}),
      ("offdiag", lambda n, p: p - I(n))]
H = [("inter(comp u, r.r)", lambda n, u, r: comp_(n, u) & compose(r, r)),
     ("union(u, conv r)", lambda n, u, r: u | conv(r)),
     ("inter(r, conv u)", lambda n, u, r: r & conv(u)),
     ("compose(r, u)", lambda n, u, r: compose(r, u)),
     ("union(r, ident)", lambda n, u, r: r | I(n)),
     ("inter(comp r, u)", lambda n, u, r: comp_(n, r) & u),
     ("compose(u, r)", lambda n, u, r: compose(u, r)),
     ("union(conv r, comp u)", lambda n, u, r: conv(r) | comp_(n, u))]


def lineages(seed="AR26-L"):
    rng = random.Random(seed)
    out = []
    for k, (n1, g1) in enumerate(G1):
        hs = rng.sample(H, 2)
        out.append([(n1, g1)] + hs)
    return out


def tasks(T, seed="AR26-L"):
    out = []
    for k, lin in enumerate(lineages(seed)):
        fs = []
        for g, (name, h) in enumerate(lin, start=1):
            if g == 1:
                f = (lambda h: (lambda n, p: h(n, p)))(h)
            else:
                prev = fs[-1]
                f = (lambda h, prev: (lambda n, p: h(n, p, prev(n, p))))(h, prev)
            fs.append(f)
            fx = (lambda f: (lambda x: None if not (isinstance(x, tuple) and len(x) == 2 and isinstance(x[0], int) and x[0] >= 1)
                             else R.B(x[0], f(*R.S(x)))))(f)
            rf, rh = random.Random(f"{seed}-fit/{k}/{g}"), random.Random(f"{seed}-hidden/{k}/{g}")
            fit = [(x, fx(x)) for x in [R._rand(rf, rf.choice((2, 3))) for _ in range(8)]]
            hid = [R._rand(rh, rh.randrange(2, 7)) for _ in range(60)]
            out.append(T(f"L26-{k}-g{g}", "rel", g, fx, fit=lambda fit=fit: fit,
                         hidden=lambda ex, hid=hid: [x for x in hid if x not in ex], meta={"lineage": k, "step": name}))
    return out
