"""AR12 P0-B (contract results/L3/L3_AR12_CONTRACT.md): autonomous discovery of algebraic roles and of a cross-domain
operation correspondence, and a transfer test nat -> list.

Step 1  properties of every operation (and operation pair) of a domain, checked on 200 sampled inputs (schema = the
        relation kinds named in the directive; the truth values, identity / absorbing terms and scopes are discovered).
Step 2  source -> target operation correspondence (same arity, injective, partial allowed) maximising
        (#property literals with the same truth value) - (#with different value); exhaustive over binary maps, beam over
        unary assignments. No correspondence is given to the system.
Step 3  transfer: source laws discovered by the system in nat (L2 <= 5 on nat data), translated to list by the
        discovered map (AUTO), random maps (RAND), the human analogy (HUMAN, a control only); NOK = list L2 <= 4 search.
Usage: python3 l3ar12_roles.py"""
import itertools, json, os, random, time
import loop2, loop3
import l3s5_axiom as X
import l3ar_families as FAM

HUMAN = {"list": {"add": "cat", "dbl": "dup", "dec": "tail", "half": "odds"}, "rel": {"max": "union", "min": "inter"}}
N = 200


def samples(dom, r):
    if dom == "nat":
        return [r.randrange(0, 40) for _ in range(N // 2)] + [r.randrange(0, 2000) for _ in range(N // 2)]
    if dom == "list":
        return [tuple(r.randrange(0, 4) for _ in range(r.randrange(0, 8))) for _ in range(N)]
    n = 3
    return [FAM.rel_rand(r, n) for _ in range(N)]


def ap(f, *a):
    try:
        if any(v is None for v in a):
            return None
        v = f(*a)
        return None if v is None or loop2.DOM["big"](v) else v
    except Exception:
        return None


def holds(pairs, need=20):
    """pairs = [(lhs, rhs)]; True / False / None (too few defined cases)"""
    d = [(a, b) for a, b in pairs if a is not None and b is not None]
    if len(d) < need:
        return None
    return all(a == b for a, b in d)


def small_terms(xs, k=2):
    out = []
    for t, s, v in X.enum_terms([("x", tuple(xs))], lambda t, i: X.ev_x(t, xs[i]), k):
        out.append((t, v))
    return out


def properties(dom, seed=0):
    loop3.set_dom(dom); X.STREAMS = X.LISTS = None
    r = random.Random(f"AR12-roles/{dom}/{seed}")
    xs, ys, zs = samples(dom, r), samples(dom, r), samples(dom, r)
    U, B = dict(loop2.UNARY), dict(loop2.BINARY)
    P = {}
    terms = [(t, v) for t, v in small_terms(xs) if t != "x" and any(a != b for a, b in zip(v, xs))]
    consts = [(t, v) for t, v in terms if len({a for a in v if a is not None}) == 1]   # identity / absorbing elements are constants
    for f, F in U.items():
        fx = [ap(F, x) for x in xs]
        P[("invol", f)] = holds([(ap(F, a), x) for a, x in zip(fx, xs)])
        P[("idem1", f)] = holds([(ap(F, a), a) for a in fx])
        conv = []
        for x in xs[:60]:
            v, ok = x, False
            for _ in range(64):
                w = ap(F, v)
                if w is None:
                    break
                if w == v:
                    ok = True; break
                v = w
            conv.append(ok)
        P[("conv", f)] = all(conv)
        d = [(x, a) for x, a in zip(xs, fx) if a is not None]
        P[("inj", f)] = len({a for _, a in d}) == len({x for x, _ in d}) if len(d) >= 20 else None
    for g, G in B.items():
        P[("comm", g)] = holds([(ap(G, x, y), ap(G, y, x)) for x, y in zip(xs, ys)])
        P[("assoc", g)] = holds([(ap(G, ap(G, x, y), z), ap(G, x, ap(G, y, z))) for x, y, z in zip(xs, ys, zs)])
        P[("idem2", g)] = holds([(ap(G, x, x), x) for x in xs])
        ident = absorb = None
        for t, v in consts:                                    # identity / absorbing constants among the system's small terms
            if ident is None and holds([(ap(G, x, e), x) for x, e in zip(xs, v)]) and holds([(ap(G, e, x), x) for x, e in zip(xs, v)]):
                ident = repr(t)
            if absorb is None and holds([(ap(G, x, e), e) for x, e in zip(xs, v)]) and holds([(ap(G, e, x), e) for x, e in zip(xs, v)]):
                absorb = repr(t)
        P[("ident", g)] = ident is not None
        P[("absorb", g)] = absorb is not None
        P[("ident_term", g)] = ident; P[("absorb_term", g)] = absorb
    for g, G in B.items():
        for h, Hh in B.items():
            if g != h:
                P[("absorption", g, h)] = holds([(ap(G, x, ap(Hh, x, y)), x) for x, y in zip(xs, ys)])
            P[("distrib", g, h)] = holds([(ap(G, x, ap(Hh, y, z)), ap(Hh, ap(G, x, y), ap(G, x, z))) for x, y, z in zip(xs, ys, zs)])
    for f, F in U.items():
        for g, G in B.items():
            P[("diag", f, g)] = holds([(ap(F, x), ap(G, x, x)) for x in xs])
            P[("hom", f, g)] = holds([(ap(F, ap(G, x, y)), ap(G, ap(F, x), ap(F, y))) for x, y in zip(xs, ys)])
            P[("antihom", f, g)] = holds([(ap(F, ap(G, x, y)), ap(G, ap(F, y), ap(F, x))) for x, y in zip(xs, ys)])
        for h, Hh in U.items():
            if f != h:
                P[("leftinv", f, h)] = holds([(ap(F, ap(Hh, x)), x) for x in xs])
    scope = {"nat": "0..39 and 0..1999", "list": "length 0..7, values 0..3", "rel": "3-node relations"}[dom]
    return P, scope


def literals(P):
    return {k: v for k, v in P.items() if k[0] not in ("ident_term", "absorb_term") and v is not None}


def score(PS, PT, m):
    """m: source op -> target op. Compare literals whose source ops are all mapped."""
    s = 0
    for k, v in PS.items():
        ops = k[1:]
        if all(o in m for o in ops):
            kt = (k[0],) + tuple(m[o] for o in ops)
            w = PT.get(kt)
            if w is not None:
                s += 1 if w == v else -1
    return s


def best_map(PS, PT, srcU, srcB, tgtU, tgtB, beam=3):
    best = (-10 ** 9, None)
    bmaps = []
    for k in range(0, min(len(srcB), len(tgtB)) + 1):
        for S in itertools.permutations(srcB, k):
            for T in itertools.permutations(tgtB, k):
                if list(T) == sorted(T) or k <= 1 or True:
                    bmaps.append(dict(zip(S, T)))
    uniq = {tuple(sorted(bm.items())): bm for bm in bmaps}
    ranked = sorted(uniq.values(), key=lambda bm: -score(PS, PT, bm))[:30]   # binary maps by their own literals
    for bm in ranked:
        cand = {}
        for f in srcU:                                      # unary candidates by their own and mixed literals
            sc = []
            for t in tgtU:
                sc.append((score(PS, PT, dict(bm, **{f: t})) - score(PS, PT, bm), t))
            sc.sort(reverse=True)
            cand[f] = [t for _, t in sc[:beam]] + [None]
        for combo in itertools.product(*[cand[f] for f in srcU]):
            used = [t for t in combo if t is not None]
            if len(used) != len(set(used)):
                continue
            m = dict(bm, **{f: t for f, t in zip(srcU, combo) if t is not None})
            s = score(PS, PT, m)
            if s > best[0]:
                best = (s, m)
    return best


def translate(t, m):
    if isinstance(t, str):
        return t
    if t[0] not in m:
        return None
    args = [translate(a, m) for a in t[1:]]
    if any(a is None for a in args):
        return None
    return (m[t[0]],) + tuple(args)


def transfer_test(mauto, out):
    """source laws over the human-analogy ops, discovered by the system in nat, translated to list"""
    rng = random.Random("AR12-transfer")
    H = HUMAN["list"]
    rows = []
    tries = 0
    while len(rows) < 12 and tries < 400:
        tries += 1
        loop3.set_dom("nat")
        U, B = ["dbl", "dec", "half"], ["add"]
        def build(s):
            if s == 0:
                return "x"
            if s == 1 or rng.random() < 0.5:
                return (rng.choice(U), build(s - 1))
            a = rng.randrange(0, s)
            return (rng.choice(B), build(a), build(s - 1 - a))
        true = build(rng.choice((3, 4, 5)))
        if FAM.tsize(true) < 3:
            continue
        nfit = FAM.inputs("nat", "fit23", rng)
        ny = [loop2.safe(true, x, []) for x in nfit]
        if any(v is None for v in ny) or len(set(ny)) < 3:
            continue
        t0 = time.process_time(); src = None
        for t, s, v in X.enum_terms([("x", tuple(nfit))], lambda t, i: X.ev_x(t, nfit[i]), 5):
            if v == tuple(ny):
                src = t; break
        cpu_src = time.process_time() - t0
        if src is None:
            continue
        loop3.set_dom("list")
        tgt = translate(true, H)
        lfit = [tuple(rng.randrange(0, 4) for _ in range(rng.randrange(1, 8))) for _ in range(16)]
        lhid = [tuple(rng.randrange(0, 4) for _ in range(rng.randrange(1, 12))) for _ in range(40)]
        ly = [loop2.safe(tgt, x, []) for x in lfit]
        if any(v is None for v in ly) or len(set(ly)) < 3:
            continue
        lhy = [loop2.safe(tgt, x, []) for x in lhid]
        if X.ev_x(src, 0) is None:
            pass
        ok = lambda t: t is not None and all(loop2.safe(t, x, []) == y for x, y in zip(lhid, lhy))
        fits = lambda t: t is not None and all(loop2.safe(t, x, []) == y for x, y in zip(lfit, ly))
        t0 = time.process_time(); nok, ncand = None, 0
        for t, s, v in X.enum_terms([("x", tuple(lfit))], lambda t, i: X.ev_x(t, lfit[i]), 4):
            ncand += 1
            if v == tuple(ly):
                nok = t; break
        cpu_nok = time.process_time() - t0
        tr = translate(src, mauto)
        auto = tr if fits(tr) else None
        trh = translate(src, H)
        human = trh if fits(trh) else None
        rr = random.Random(f"AR12-rand/{len(rows)}")
        tu, tb = list(loop2.UNARY), list(loop2.BINARY)
        rsolved = 0
        for _ in range(200):
            m = {}
            for f in ("dbl", "dec", "half", "inc", "sq"):
                m[f] = rr.choice(tu)
            for g in ("add", "mul", "max", "min", "sub", "div", "mod"):
                m[g] = rr.choice(tb)
            t = translate(src, m)
            rsolved += bool(fits(t) and ok(t))
        rows.append({"true_nat": repr(true), "source_found": repr(src), "cpu_source": round(cpu_src, 3), "target": repr(tgt),
                     "NOK": {"law": repr(nok), "correct": ok(nok), "candidates": ncand, "cpu": round(cpu_nok, 3)},
                     "AUTO": {"law": repr(auto), "correct": ok(auto), "translation": repr(tr)},
                     "HUMAN": {"law": repr(human), "correct": ok(human)},
                     "RAND": {"correct_rate": rsolved / 200}})
        print(json.dumps(rows[-1])[:400], flush=True)
    out["transfer"] = rows
    out["transfer_summary"] = {"tasks": len(rows), "NOK": sum(r["NOK"]["correct"] for r in rows),
                               "NOK_wrong": sum(1 for r in rows if r["NOK"]["law"] != "None" and not r["NOK"]["correct"]),
                               "AUTO": sum(r["AUTO"]["correct"] for r in rows),
                               "AUTO_wrong": sum(1 for r in rows if r["AUTO"]["law"] != "None" and not r["AUTO"]["correct"]),
                               "HUMAN": sum(r["HUMAN"]["correct"] for r in rows),
                               "RAND_mean": round(sum(r["RAND"]["correct_rate"] for r in rows), 2),
                               "NOK_candidates": sum(r["NOK"]["candidates"] for r in rows)}


def main():
    t0 = time.process_time()
    out = {"properties": {}, "maps": {}}
    P = {}
    for dom in ("nat", "list", "rel"):
        P[dom], scope = properties(dom)
        out["properties"][dom] = {"scope": scope, "true": sorted(" ".join(map(str, k)) for k, v in P[dom].items() if v is True),
                                  "terms": {str(k): v for k, v in P[dom].items() if k[0] in ("ident_term", "absorb_term") and v}}
    loop3.set_dom("nat"); sU, sB = list(loop2.UNARY), list(loop2.BINARY)
    for tgt in ("list", "rel"):
        loop3.set_dom(tgt); tU, tB = list(loop2.UNARY), list(loop2.BINARY)
        LS, LT = literals(P["nat"]), literals(P[tgt])
        sc, m = best_map(LS, LT, sU, sB, tU, tB)
        hs = score(LS, LT, HUMAN[tgt])
        rr = random.Random(f"AR12-randmap/{tgt}")
        rs = []
        for _ in range(200):
            mm = {}
            for f in sU:
                mm[f] = rr.choice(tU)
            for g in rr.sample(sB, min(len(sB), len(tB))):
                mm[g] = rr.choice(tB)
            rs.append(score(LS, LT, mm))
        agree = sum(1 for k, v in HUMAN[tgt].items() if m.get(k) == v)
        out["maps"][tgt] = {"auto": m, "auto_score": sc, "human": HUMAN[tgt], "human_score": hs,
                            "random_score_mean": round(sum(rs) / len(rs), 2), "random_score_max": max(rs),
                            "agreement_with_human": f"{agree}/{len(HUMAN[tgt])}"}
        print(tgt, out["maps"][tgt], flush=True)
    transfer_test(out["maps"]["list"]["auto"], out)
    out["cpu"] = round(time.process_time() - t0, 1)
    os.makedirs("results/L3/ar12/B", exist_ok=True)
    json.dump(out, open("results/L3/ar12/B/roles.json", "w"), indent=1, default=str)
    print(json.dumps(out["transfer_summary"]))


if __name__ == "__main__":
    main()
