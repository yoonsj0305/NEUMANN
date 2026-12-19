"""AR13 P0-B amendment 1 (H-B2, scarce target data: 4 fit points; equations relying on source-only properties are not
transferred, by the empirical generic-rate test). Based on l3ar13_axioms.py. Transfer of a law's characterising equations (axioms) instead of
its surface term, nat -> list.

For each source law F (the term the system found in nat), the schema equations true for F on 200 nat samples are
extracted: commutation F(u(x)) = v(F(x)), homomorphism F(g(x,y)) = h(F(x),F(y)), antihomomorphism F(g(x,y)) = h(F(y),F(x)),
identity preservation F(e_g) = e_h. They are translated by an operation correspondence (true-property score, pre-registered
here; human analogy; random) and used in the target domain to choose, among the list terms (size <= 5) consistent with the
target fit data, the one that satisfies every translated equation on 30 target samples. Unique -> transfer; none or several
-> withheld (the smallest satisfying one is recorded separately as "EQ-select"). All properties are sample observations.
Usage: python3 l3ar13_axioms.py"""
import json, os, random, time
import loop2, loop3
import l3s5_axiom as X
import l3ar12_roles as R

CAP = 200000


def pscore(PS, PT, m):
    s = 0
    for k, v in PS.items():
        ops = k[1:]
        if all(o in m for o in ops):
            w = PT.get((k[0],) + tuple(m[o] for o in ops))
            if w is None:
                continue
            if v and w:
                s += 1
            elif v or w:
                s -= 1
    return s


def ap(f, *a):
    return R.ap(f, *a)


def equations(F, dom, P, xs, ys):
    """schema equations true for the function F on the domain samples xs (ys: second samples for binary ones)"""
    loop3.set_dom(dom)
    U, B = dict(loop2.UNARY), dict(loop2.BINARY)
    E = []
    Fx = [F(x) for x in xs]
    for u, Uu in U.items():
        for v, Uv in U.items():
            if R.holds([(F(ap(Uu, x)), ap(Uv, fx)) for x, fx in zip(xs, Fx)]):
                E.append(("comm", u, v))
    for g, G in B.items():
        for h, Hh in B.items():
            if R.holds([(F(ap(G, x, y)), ap(Hh, F(x), F(y))) for x, y in zip(xs, ys)]):
                E.append(("hom", g, h))
            if R.holds([(F(ap(G, x, y)), ap(Hh, F(y), F(x))) for x, y in zip(xs, ys)]):
                E.append(("antihom", g, h))
    for g in B:
        for h in B:
            eg, eh = P.get(("ident_term", g)), P.get(("ident_term", h))
            if eg and eh:
                ve = X.ev_x(X._lit(eg), xs[0]); vh = X.ev_x(X._lit(eh), xs[0])
                if ve is not None and F(ve) == vh:
                    E.append(("ident", g, h))
    return E


def satisfies(T, eqs, m, PT, xs, ys):
    """T (list term) satisfies every translated equation on the list samples"""
    U, B = loop2.UNARY, loop2.BINARY
    f = lambda x: loop2.safe(T, x, [])
    for kind, a, b in eqs:
        ta, tb = m.get(a), m.get(b)
        if kind == "comm":
            ok = R.holds([(f(ap(U[ta], x)), ap(U[tb], f(x))) for x in xs], need=10)
        elif kind == "hom":
            ok = R.holds([(f(ap(B[ta], x, y)), ap(B[tb], f(x), f(y))) for x, y in zip(xs, ys)], need=10)
        elif kind == "antihom":
            ok = R.holds([(f(ap(B[ta], x, y)), ap(B[tb], f(y), f(x))) for x, y in zip(xs, ys)], need=10)
        else:
            ea, eb = PT.get(("ident_term", ta)), PT.get(("ident_term", tb))
            if not (ea and eb):
                ok = None
            else:
                ok = f(X.ev_x(X._lit(ea), xs[0])) == X.ev_x(X._lit(eb), xs[0])
        if ok is False:
            return False
    return True


def translatable(eqs, m):
    return [e for e in eqs if e[1] in m and e[2] in m]


def generic_rate(dom, eq, P, xs, ys):
    """fraction of the domain's small terms (size <= 2) that satisfy the equation type with these operations"""
    loop3.set_dom(dom)
    terms = [t for t, s, v in X.enum_terms([("x", tuple(xs[:20]))], lambda t, i: X.ev_x(t, xs[i]), 2)]
    good = 0
    for t in terms:
        f = (lambda t: (lambda x: loop2.safe(t, x, [])))(t)
        good += bool(equations_one(f, dom, P, xs[:40], ys[:40], eq))
    return good / max(1, len(terms))


def equations_one(F, dom, P, xs, ys, eq):
    U, B = loop2.UNARY, loop2.BINARY
    kind, a, b = eq
    if kind == "comm":
        return R.holds([(F(ap(U[a], x)), ap(U[b], F(x))) for x in xs], need=10)
    if kind == "hom":
        return R.holds([(F(ap(B[a], x, y)), ap(B[b], F(x), F(y))) for x, y in zip(xs, ys)], need=10)
    if kind == "antihom":
        return R.holds([(F(ap(B[a], x, y)), ap(B[b], F(y), F(x))) for x, y in zip(xs, ys)], need=10)
    ea, eb = P.get(("ident_term", a)), P.get(("ident_term", b))
    if not (ea and eb):
        return None
    return F(X.ev_x(X._lit(ea), xs[0])) == X.ev_x(X._lit(eb), xs[0])


SHARED_CACHE = {}


def shared(eq, m, P, nx, ny, lx, ly):
    """transfer only if the equation is not more generic in the source than its image in the target"""
    key = (eq, tuple(sorted(m.items())))
    if key not in SHARED_CACHE:
        rs = generic_rate("nat", eq, P["nat"], nx, ny)
        te = (eq[0], m[eq[1]], m[eq[2]])
        rt = generic_rate("list", te, P["list"], lx, ly)
        SHARED_CACHE[key] = rs <= rt
    return SHARED_CACHE[key]


def main():
    t00 = time.process_time()
    P = {d: R.properties(d)[0] for d in ("nat", "list")}
    LS, LT = R.literals(P["nat"]), R.literals(P["list"])
    loop3.set_dom("nat"); sU, sB = list(loop2.UNARY), list(loop2.BINARY)
    loop3.set_dom("list"); tU, tB = list(loop2.UNARY), list(loop2.BINARY)
    R.score = pscore
    sc, mauto = R.best_map(LS, LT, sU, sB, tU, tB)
    rr = random.Random("AR13-randmaps")
    rand_maps = []
    for _ in range(10):
        mm = {f: rr.choice(tU) for f in sU}
        for g in rr.sample(sB, len(tB)):
            mm[g] = rr.choice(tB)
        rand_maps.append(mm)
    out = {"map_auto": mauto, "map_auto_score": sc, "map_human": R.HUMAN["list"], "map_human_score": pscore(LS, LT, R.HUMAN["list"]),
           "tasks": []}
    print("auto map", mauto, sc, flush=True)
    rng = random.Random("AR12-transfer")                        # the AR12 generator and seed, extended to 24 tasks
    rs = random.Random("AR13-samples")
    loop3.set_dom("nat"); nx = [rs.randrange(0, 40) for _ in range(100)] + [rs.randrange(0, 2000) for _ in range(100)]
    ny = [rs.randrange(0, 40) for _ in range(100)] + [rs.randrange(0, 2000) for _ in range(100)]
    lx = [tuple(rs.randrange(0, 4) for _ in range(rs.randrange(0, 7))) for _ in range(30)]
    ly2 = [tuple(rs.randrange(0, 4) for _ in range(rs.randrange(0, 7))) for _ in range(30)]
    tries = 0
    while len(out["tasks"]) < 24 and tries < 800:
        tries += 1
        loop3.set_dom("nat")
        U, Bo = ["dbl", "dec", "half"], ["add"]

        def build(s):
            if s == 0:
                return "x"
            if s == 1 or rng.random() < 0.5:
                return (rng.choice(U), build(s - 1))
            a = rng.randrange(0, s)
            return (rng.choice(Bo), build(a), build(s - 1 - a))
        true = build(rng.choice((3, 4, 5)))
        if R.FAM.tsize(true) < 3:
            continue
        nfit = R.FAM.inputs("nat", "fit23", rng)
        nyv = [loop2.safe(true, x, []) for x in nfit]
        if any(v is None for v in nyv) or len(set(nyv)) < 3:
            continue
        src = None
        for t, s, v in X.enum_terms([("x", tuple(nfit))], lambda t, i: X.ev_x(t, nfit[i]), 5):
            if v == tuple(nyv):
                src = t; break
        if src is None:
            continue
        loop3.set_dom("list")
        tgt = R.translate(true, R.HUMAN["list"])
        lfit = [tuple(rng.randrange(0, 4) for _ in range(rng.randrange(1, 8))) for _ in range(16)][:4]   # H-B2: 4 points
        lhid = [tuple(rng.randrange(0, 4) for _ in range(rng.randrange(1, 12))) for _ in range(40)]
        lyv = [loop2.safe(tgt, x, []) for x in lfit]
        if any(v is None for v in lyv) or len(set(lyv)) < 2:
            continue
        lhy = [loop2.safe(tgt, x, []) for x in lhid]
        ok = lambda t: t is not None and all(loop2.safe(t, x, []) == y for x, y in zip(lhid, lhy))
        # source equations (nat)
        loop3.set_dom("nat")
        F = lambda x, src=src: loop2.safe(src, x, [])
        eqs = equations(F, "nat", P["nat"], nx, ny)
        loop3.set_dom("list")
        t0 = time.process_time()
        D = []                                                  # data-consistent list terms, size <= 5, in size order
        for t, s, v in X.enum_terms([("x", tuple(lfit))], lambda t, i: X.ev_x(t, lfit[i]), 5, cap=CAP):
            if v == tuple(lyv):
                D.append(t)
        cpu_D = time.process_time() - t0
        nok4 = next((t for t in D if R.FAM.tsize(t) <= 4), None)
        row = {"true_nat": repr(true), "source_found": repr(src), "target": repr(tgt), "source_equations": [list(e) for e in eqs],
               "data_consistent_classes": len(D), "cpu_enum": round(cpu_D, 2),
               "NOK": {"law": repr(nok4), "correct": ok(nok4)}, "NOK5": {"law": repr(D[0]) if D else None, "correct": ok(D[0] if D else None)}}
        for name, m in (("AUTO", mauto), ("HUMAN", R.HUMAN["list"])):
            te = [e for e in translatable(eqs, m) if shared(tuple(e), m, P, nx, ny, lx, ly2)]
            sat = [t for t in D if satisfies(t, te, m, P["list"], lx, ly2)] if te else []
            dec = sat[0] if len(sat) == 1 else None
            row[f"EQ-{name}"] = {"translated_equations": len(te), "satisfying": len(sat), "law": repr(dec), "correct": ok(dec),
                                 "withheld": dec is None, "select_law": repr(sat[0]) if sat else None,
                                 "select_correct": ok(sat[0] if sat else None)}
            tr = R.translate(src, m)
            fits = tr is not None and all(loop2.safe(tr, x, []) == y for x, y in zip(lfit, lyv))
            row[f"SURF-{name}"] = {"law": repr(tr if fits else None), "correct": ok(tr if fits else None)}
        rc = 0
        for m in rand_maps:
            te = [e for e in translatable(eqs, m) if shared(tuple(e), m, P, nx, ny, lx, ly2)]
            sat = [t for t in D if satisfies(t, te, m, P["list"], lx, ly2)] if te else []
            rc += len(sat) == 1 and ok(sat[0])
        row["EQ-RAND"] = {"correct_rate": rc / len(rand_maps)}
        out["tasks"].append(row)
        print(len(out["tasks"]), json.dumps({k: row[k] for k in ("NOK", "NOK5", "EQ-AUTO", "EQ-HUMAN", "EQ-RAND")})[:500], flush=True)
    T = out["tasks"]
    summ = {"tasks": len(T)}
    for a in ("NOK", "NOK5", "EQ-AUTO", "EQ-HUMAN", "SURF-AUTO", "SURF-HUMAN"):
        summ[a] = {"correct": sum(r[a]["correct"] for r in T),
                   "wrong": sum(1 for r in T if r[a]["law"] not in (None, "None") and not r[a]["correct"])}
        if a.startswith("EQ"):
            summ[a]["withheld"] = sum(r[a]["withheld"] for r in T)
            summ[a]["select_correct"] = sum(r[a]["select_correct"] for r in T)
            summ[a]["select_wrong"] = sum(1 for r in T if r[a]["select_law"] not in (None, "None") and not r[a]["select_correct"])
    summ["EQ-RAND"] = {"correct_mean": round(sum(r["EQ-RAND"]["correct_rate"] for r in T), 2)}
    out["summary"] = summ; out["cpu"] = round(time.process_time() - t00, 1)
    os.makedirs("results/L3/ar13/B", exist_ok=True)
    json.dump(out, open("results/L3/ar13/B/axioms_scarce.json", "w"), indent=1, default=str)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
