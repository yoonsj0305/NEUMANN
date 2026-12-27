"""AR14 P0-B (contract results/L3/L3_AR14_CONTRACT.md): generative axiom transfer -- constructing a target law from a
transferred axiom (free-monoid homomorphism) instead of searching for a term.

Source (nat): tasks whose laws the system finds by L2 search; the axiom F(add(x, y)) = add(F(x), F(y)) is checked on
200 nat samples (OBSERVED). Correspondence: the AR13 true-property map (autonomous). Target (list): the image g of add is
checked to decompose every non-empty input, x = g(h(x), t(x)) with t converging to g's identity (OBSERVED). Construction
(human-coded universal property; the system decides when to use it): F(x) = g(F(h(x)), F(t(x))), F(identity) = identity,
F on one-element inputs = G(a), with G solved from the target fit data by symbolic evaluation (placeholders aligned with the
observed outputs). Used only if the alignment is unique and consistent and G is known for every symbol 0..3; otherwise
withheld (the arm falls back to NOK). Usage: python3 l3ar14_generative.py"""
import itertools, json, os, random, time
import loop2, loop3
import l3s5_axiom as X
import l3ar12_roles as R, l3ar13_axioms as A13

SYM = (0, 1, 2, 3)


def rand_list(r, lo, hi):
    return tuple(r.choice(SYM) for _ in range(r.randrange(lo, hi + 1)))


def decomposition(g):
    """unary pair (h, t) with x = g(h(x), t(x)) on non-empty samples and t^n(x) reaching the identity ()"""
    loop3.set_dom("list")
    U, B = loop2.UNARY, loop2.BINARY
    r = random.Random("AR14-decomp")
    xs = [rand_list(r, 1, 9) for _ in range(200)]
    for h, t in itertools.permutations(U, 2):
        if R.holds([(R.ap(B[g], R.ap(U[h], x), R.ap(U[t], x)), x) for x in xs]):
            ok = True
            for x in xs[:50]:
                v, n = x, 0
                while v and n < 40:
                    v = R.ap(U[t], v); n += 1
                    if v is None:
                        break
                ok &= v == ()
            if ok:
                return h, t
    return None


def F_sym(x, g, h, t, G, depth=0):
    """the homomorphism applied to x with G (may hold placeholders)"""
    U, B = loop2.UNARY, loop2.BINARY
    if x == ():
        return ()
    if len(x) == 1:
        return G[x[0]]
    a, b = U[h](x), U[t](x)
    if a == x or b == x or depth > 60:
        return None
    fa, fb = F_sym(a, g, h, t, G, depth + 1), F_sym(b, g, h, t, G, depth + 1)
    if fa is None or fb is None:
        return None
    return B[g](fa, fb)


def solve_G(fit, g, h, t, maxlen=4):
    """all G (per observed symbol) making F_G reproduce every fit point; placeholders ("p", a, j) for G(a)[j]"""
    seen = sorted({a for x, _ in fit for a in x})
    sols = []
    for L in itertools.product(range(0, maxlen + 1), repeat=len(seen)):
        Gs = {a: tuple(("p", a, j) for j in range(n)) for a, n in zip(seen, L)}
        val, ok = {}, True
        for x, y in fit:
            s = F_sym(x, g, h, t, Gs)
            if s is None or y is None or len(s) != len(y):
                ok = False; break
            for p, v in zip(s, y):
                if val.setdefault(p, v) != v:
                    ok = False; break
            if not ok:
                break
        if ok:
            sols.append({a: tuple(val.get(("p", a, j)) for j in range(n)) for a, n in zip(seen, L)})
            if len(sols) > 1:
                break
    return sols


def first_l2(fit, k, cap=200000):
    xs = [x for x, _ in fit]; ys = tuple(y for _, y in fit)
    for t, s, v in X.enum_terms([("x", tuple(xs))], lambda t, i: X.ev_x(t, xs[i]), k, cap=cap):
        if v == ys:
            return t
    return None


def main():
    t00 = time.process_time()
    out = {}
    # source: nat laws found by the system, add-homomorphism axiom observed
    loop3.set_dom("nat"); X.STREAMS = X.LISTS = None
    rs = random.Random("AR14-B-source")
    src = []
    for k_ in (2, 3, 4, 5, 6):
        xs = sorted(rs.sample(range(0, 60), 16)); ys = [k_ * x for x in xs]
        t = first_l2(list(zip(xs, ys)), 4)
        if t is None:
            continue
        f = lambda x, t=t: loop2.safe(t, x, [])
        nx = [rs.randrange(0, 500) for _ in range(200)]; ny = [rs.randrange(0, 500) for _ in range(200)]
        hom = R.holds([(f(a + b), f(a) + f(b)) for a, b in zip(nx, ny)])
        src.append({"k": k_, "law": repr(t), "add_hom": "OBSERVED" if hom else "REFUTED"})
    axiom = all(s["add_hom"] == "OBSERVED" for s in src) and bool(src)
    out["source"] = src; out["source_axiom_add_hom"] = "OBSERVED" if axiom else "UNKNOWN"
    # autonomous correspondence (AR13 true-property score)
    P = {d: R.properties(d)[0] for d in ("nat", "list")}
    LS, LT = R.literals(P["nat"]), R.literals(P["list"])
    loop3.set_dom("nat"); sU, sB = list(loop2.UNARY), list(loop2.BINARY)
    loop3.set_dom("list"); tU, tB = list(loop2.UNARY), list(loop2.BINARY)
    R.score = A13.pscore
    sc, m = R.best_map(LS, LT, sU, sB, tU, tB)
    out["map_auto"] = m
    dec = {g: decomposition(g) for g in tB}
    out["decompositions"] = {g: (list(d) if d else None) for g, d in dec.items()}
    print("map", m, "decomp", out["decompositions"], "source", src, flush=True)
    # targets
    loop3.set_dom("list")
    r = random.Random("AR14-B")
    hidden = [rand_list(r, 1, 10) for _ in range(40)]
    tasks = []
    while sum(1 for t in tasks if t["kind"] == "HOM") < 16:
        G = {a: tuple(r.choice(SYM) for _ in range(r.randrange(1, 4))) for a in SYM}
        f = (lambda G: (lambda x: tuple(v for a in x for v in G[a])))(G)
        tasks.append({"kind": "HOM", "f": f, "desc": repr(G)})
    tries = 0
    while sum(1 for t in tasks if t["kind"] == "NONHOM") < 16 and tries < 2000:
        tries += 1
        term = R.FAM.rand_term(r, ["x"], r.choice((2, 3, 4)), need="x")
        if term is None:
            continue
        f = (lambda term: (lambda x: loop2.safe(term, x, [])))(term)
        sx = [rand_list(r, 1, 6) for _ in range(40)]; sy = [rand_list(r, 1, 6) for _ in range(40)]
        if R.holds([(f(a + b), (f(a) or ()) + (f(b) or ())) for a, b in zip(sx, sy)], need=10) is not False:
            continue
        if any(f(x) is None for x in hidden):
            continue
        tasks.append({"kind": "NONHOM", "f": f, "desc": repr(term)})
    rows = []
    for amb, nfit in (("low", 16), ("high", 3)):
        for i, T in enumerate(tasks):
            rr = random.Random(f"AR14-B-fit/{amb}/{i}")
            fit = [(x, T["f"](x)) for x in (rand_list(rr, 1, 7) for _ in range(nfit))]
            if any(y is None for _, y in fit):
                continue
            hy = [T["f"](x) for x in hidden]
            ok = lambda F: F is not None and all(F(x) == y for x, y in zip(hidden, hy))
            row = {"kind": T["kind"], "amb": amb, "task": T["desc"][:80]}
            t0 = time.process_time(); n4 = first_l2(fit, 4); c4 = time.process_time() - t0
            fn = lambda t: (lambda x: loop2.safe(t, x, [])) if t is not None else None
            row["NOK"] = {"correct": ok(fn(n4)), "answered": n4 is not None, "cpu": round(c4, 3)}
            t0 = time.process_time(); n5 = first_l2(fit, 5); c5 = time.process_time() - t0
            row["NOK5"] = {"correct": ok(fn(n5)), "answered": n5 is not None, "cpu": round(c5, 3)}

            def construct(g):
                if not axiom or g not in dec or dec[g] is None:
                    return None, "no axiom / no decomposition"
                h, t = dec[g]
                sols = solve_G(fit, g, h, t)
                if len(sols) != 1:
                    return None, f"alignment solutions {len(sols)}"
                G = sols[0]
                if set(G) != set(SYM) or any(v is None for w in G.values() for v in w):
                    return None, "generator values incomplete"
                return (lambda x, G=G, g=g, h=h, t=t: F_sym(x, g, h, t, G)), "constructed"

            t0 = time.process_time()
            Fa, why = construct(m.get("add"))
            ca = time.process_time() - t0
            if Fa is not None:
                row["AUTO"] = {"correct": ok(Fa), "answered": True, "constructed": True, "why": why, "cpu": round(ca + 0.0, 3)}
            else:
                row["AUTO"] = {"correct": row["NOK"]["correct"], "answered": row["NOK"]["answered"], "constructed": False, "why": why,
                               "cpu": round(ca + c4, 3)}
            rc = rw = 0
            for g in tB:                                     # random correspondence: add -> each binary op, averaged
                Fr, _ = construct(g)
                if Fr is not None:
                    rc += ok(Fr); rw += not ok(Fr)
                else:
                    rc += row["NOK"]["correct"]; rw += row["NOK"]["answered"] and not row["NOK"]["correct"]
            row["RAND"] = {"correct": rc / len(tB), "wrong": rw / len(tB)}
            rows.append(row)
    summ = {}
    for kind in ("HOM", "NONHOM"):
        for amb in ("low", "high"):
            S = [r_ for r_ in rows if r_["kind"] == kind and r_["amb"] == amb]
            d = {"n": len(S)}
            for a in ("NOK", "NOK5", "AUTO"):
                d[a] = {"correct": sum(x[a]["correct"] for x in S),
                        "wrong": sum(1 for x in S if x[a]["answered"] and not x[a]["correct"]),
                        "cpu": round(sum(x[a]["cpu"] for x in S), 2)}
            d["AUTO"]["constructed"] = sum(x["AUTO"]["constructed"] for x in S)
            d["AUTO"]["constructed_wrong"] = sum(1 for x in S if x["AUTO"]["constructed"] and not x["AUTO"]["correct"])
            d["RAND"] = {"correct": round(sum(x["RAND"]["correct"] for x in S), 2), "wrong": round(sum(x["RAND"]["wrong"] for x in S), 2)}
            summ[f"{kind}/{amb}"] = d
    out["rows"] = rows; out["summary"] = summ; out["cpu"] = round(time.process_time() - t00, 1)
    os.makedirs("results/L3/ar14/B", exist_ok=True)
    json.dump(out, open("results/L3/ar14/B/generative.json", "w"), indent=1, default=str)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
