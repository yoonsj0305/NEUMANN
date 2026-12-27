"""AR21 independent task set X21 (seed "AR21-X"): list HOM/ANTI/NON, nat c*x / NON, rel EQ-FREE / FREE-HOM / EQ-HOM / NON.
Generation 2 = even index, generation 3 = odd index (the library carries structure knowledge from 2 to 3)."""
import random, itertools
import loop2, loop3
import l3ar12_roles as R12
import l3struct as LS

SYM = (0, 1, 2, 3)


def _list_in(r, lo=1, hi=7):
    return tuple(r.choice(SYM) for _ in range(r.randrange(lo, hi + 1)))


def tasks(T, seed="AR21-X"):
    out = []
    r = random.Random(seed)
    # list
    loop3.set_dom("list")
    specs = []
    for kind in ("HOM", "ANTI"):
        for _ in range(6):
            G = {a: tuple(r.choice(SYM) for _ in range(r.randrange(1, 4))) for a in SYM}
            f = (lambda G: (lambda x: tuple(v for a in x for v in G[a])))(G) if kind == "HOM" else \
                (lambda G: (lambda x: tuple(v for a in reversed(x) for v in G[a])))(G)
            specs.append(("list", f"list-{kind}", f, repr(G)))
    n = 0
    while n < 4:
        t = R12.FAM.rand_term(r, ["x"], r.choice((2, 3, 4)), need="x")
        if t is None:
            continue
        f = (lambda t: (lambda x: loop2.safe(t, x, [])))(t)
        xs = [_list_in(r) for _ in range(30)]
        if any(f(x) is None or len(f(x)) > 60 for x in xs):
            continue
        ys = [(_list_in(r, 1, 4), _list_in(r, 1, 4)) for _ in range(20)]
        if all(f(a + b) == f(a) + f(b) for a, b in ys) or all(f(a + b) == f(b) + f(a) for a, b in ys):
            continue
        specs.append(("list", "list-NON", f, repr(t))); n += 1
    # nat
    loop3.set_dom("nat")
    for _ in range(6):
        c = r.randrange(11, 61)
        specs.append(("nat", "nat-HOM", (lambda c: (lambda x: c * x))(c), f"{c}*x"))
    n = 0
    while n < 4:
        t = R12.FAM.rand_term(r, ["x"], r.choice((1, 2, 3)), need="x")
        if t is None:
            continue
        f = (lambda t: (lambda x: loop2.safe(t, x, [])))(t)
        if any(f(x) is None or f(x) > 10 ** 7 for x in range(0, 301, 13)):
            continue
        if all(f(a + b) == f(a) + f(b) for a, b in ((r.randrange(0, 150), r.randrange(0, 150)) for _ in range(30))):
            continue
        specs.append(("nat", "nat-NON", f, repr(t))); n += 1
    # rel (carrier sizes <= 3)
    loop3.set_dom("rel")
    S = LS.structure("rel")
    V = S["V"]; union = loop2.BINARY["union"]
    JI = S["ops"]["union"]["JI"]
    aut = LS.get_aut(S)
    idx = {v: i for i, v in enumerate(V)}
    by_n = {}
    for v in V:
        by_n.setdefault(v[0], []).append(v)

    def free(img):
        def f(x):
            if x is None or x[0] > 3:
                return None
            acc = (x[0], 0)
            for j in JI:
                if j[0] == x[0] and union(j, x) == x:
                    acc = union(acc, img[j])
            return acc
        return f
    for _ in range(6):
        specs.append(("rel", "rel-FREE-HOM", free({j: r.choice(by_n[j[0]]) for j in JI}), "free atom images"))
    for _ in range(6):
        img = {}
        done = set()
        for j in JI:
            if j in done:
                continue
            orb = {V[s[idx[j]]] for s in aut}
            done |= orb
            stab = [s for s in aut if s[idx[j]] == idx[j]]
            atoms_n = [a for a in JI if a[0] == j[0]]
            sorbs, seen = [], set()
            for a in atoms_n:
                if a in seen:
                    continue
                o = {V[s[idx[a]]] for s in stab}; seen |= o; sorbs.append(o)
            pick = [o for o in sorbs if r.random() < 0.5] or [sorbs[0]]
            im = (j[0], 0)
            for o in pick:
                for a in o:
                    im = union(im, a)
            for s in aut:
                img.setdefault(V[s[idx[j]]], V[s[idx[im]]])
        specs.append(("rel", "rel-EQ-FREE", free(img), "equivariant atom images"))
    samp = [(r.choice(by_n[k]), r.choice(by_n[k])) for k in (2, 3) for _ in range(40)]
    seen_sig, nh, nn = set(), 0, 0
    tries = 0
    while (nh < 4 or nn < 4) and tries < 4000:
        tries += 1
        t = R12.FAM.rand_term(r, ["x"], r.choice((1, 2, 3)), need="x")
        if t is None:
            continue
        f = (lambda t: (lambda x: loop2.safe(t, x, [])))(t)
        if any(f(v) is None for v in V[::9]):
            continue
        sig = tuple(f(v) for v in V[::13])
        if sig in seen_sig:
            continue
        seen_sig.add(sig)
        hom = all(f(union(a, b)) == union(f(a), f(b)) for a, b in samp)
        if hom and nh < 4:
            specs.append(("rel", "rel-EQ-HOM", f, repr(t))); nh += 1
        elif not hom and nn < 4:
            specs.append(("rel", "rel-NON", f, repr(t))); nn += 1
    for i, (dom, kind, f, desc) in enumerate(specs):
        rf = random.Random(f"{seed}-fit/{i}")
        rh = random.Random(f"{seed}-hidden/{i}")
        if dom == "list":
            fit_x = [_list_in(rf) for _ in range(8)]; hid = [_list_in(rh) for _ in range(60)]
        elif dom == "nat":
            fit_x = [rf.randrange(0, 301) for _ in range(8)]; hid = [rh.randrange(0, 301) for _ in range(60)]
        else:
            fit_x = [rf.choice(by_n[rf.choice((2, 3))]) for _ in range(8)]; hid = [rh.choice(V) for _ in range(60)]
        loop3.set_dom(dom)
        fit = [(x, f(x)) for x in fit_x]
        out.append(T(f"{'X22' if seed == 'AR22-X' else 'X21'}-{i}-{kind}", dom, 2 + (i % 2), f, fit=lambda fit=fit: fit,
                     hidden=lambda ex, hid=hid: [x for x in hid if x not in ex], meta={"kind": kind, "desc": desc}))
    return out
