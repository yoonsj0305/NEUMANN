"""AR11 task sets (contract results/L3/L3_AR11_CONTRACT.md).

S2  sealed towers for track B (seed "AR11-S2"): the S1 rule of l3ar10_lineages (each generation applies the previous
    generation's law to a non-input subterm; not L2 <= 4, not C1 <= 3), nat and rel, 6 towers x 5 generations.
S3  sealed revision-ripple lineages (seed "AR11-S3", nat, 4 lineages x 4 generations), passed on cumulatively:
    g1  6 points underdetermine the law: the learner stores the shortest H1, which differs from the true T1 inside the g1
        scale (the AR4 "wrong" rule, l3ar4_lineages.make).
    g2  F2 = C(T1(s(x))) with fit points where H1(s(x)) = T1(s(x)): explained by LC over H1 (so the stored law uses H1),
        not by L2 <= 4, not by C1 <= 3 over H1.
    g3  the AR4 revision trigger: t(x, T1(x)) with points where H1 != T1 (C1 over T1 fits, C1 over H1 does not).
    g4  C4(F2(s4(x))) with points where the F2 built on H1 is wrong: explained by LC over the true F2 (size <= 3); not by
        L2, not by C1 over F2(H1) or T1, not by LC over {T1} or over {F2(H1)} (size <= 3).
Usage: python3 l3ar11_lineages.py  -> results/L3/ar11/families_S2.json, families_S3.json"""
import json, os, random
import loop2, loop3
import l3s5_axiom as X, l3s7_axiom as S7
import l3ar_families as FAM, l3ar4_lineages as L4, l3ar10_lineages as L10

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results/L3/ar11")


def build_S2():
    L10.TOWERS, L10.GENS = 6, 5
    out = {"seed": "AR11-S2", "towers": {}}
    for dom in ("nat", "rel"):
        loop3.set_dom(dom); X.STREAMS = X.LISTS = None
        r = random.Random(f"AR11-S2/{dom}")
        hidden = FAM.inputs(dom, "hidden", random.Random(f"AR11-S2-hidden/{dom}"))
        got, tries = [], 0
        while len(got) < L10.TOWERS and tries < 6000:
            tries += 1
            tw = L10.tower(dom, r, hidden)
            if tw is None:
                continue
            terms, fits = tw
            got.append({"terms": [repr(t) for t in terms],
                        "fit": {str(g): [list(x) if isinstance(x, tuple) else x for x in fits[g]] for g in fits}})
            print("S2", dom, len(got), tries, [repr(t) for t in terms], flush=True)
        out["towers"][dom] = {"tries": tries, "towers": got}
    os.makedirs(OUT, exist_ok=True)
    json.dump(out, open(os.path.join(OUT, "families_S2.json"), "w"), indent=1)


def lc_fit(xs, ys, ops, k=3):
    """first LC term (size <= k) over the base operations plus ops {name: function} that uses an op and fits"""
    U0 = loop2.UNARY
    loop2.UNARY = dict(U0)
    for n, f in ops.items():
        loop2.UNARY[n] = S7.lc_op(f)
    try:
        for t, s, v in X.enum_terms([("x", tuple(xs))], lambda t, i: X.ev_x(t, xs[i]), k):
            if v == tuple(ys) and any(n in repr(t) for n in ops):
                return t
    finally:
        loop2.UNARY = U0
    return None


def lc_fn(t, ops):
    fns = {n: S7.lc_op(f) for n, f in ops.items()}
    return lambda x: S7.lc_eval(t, x, fns)


def lineage_S3(r, hidden):
    dom = "nat"
    L = L4.make(dom, "wrong", r)
    if L is None:
        return None
    T1, H1 = X._lit(L["T1"]), X._lit(L["H1"])
    fT, fH = L4.fn(T1), L4.fn(H1)
    fit1 = [x for x in L["fit"]["1"]]
    for _ in range(300):
        c = L10.rand_lc(r, r.choice((2, 3)))
        if not L10.p_inner(c):
            continue
        F2 = lc_fn(c, {"P": fT}); F2old = lc_fn(c, {"P": fH})
        cand = FAM.inputs(dom, "fit23", r) + list(range(0, 60))
        pts = [x for x in dict.fromkeys(cand) if F2(x) is not None and F2(x) == F2old(x)][:16]
        if len(pts) < 12:
            continue
        ys = [F2(x) for x in pts]
        if len(set(ys)) < 3 or L10.fit_l2(pts, ys) is not None or L10.fit_c1(pts, ys, fH) is not None:
            continue
        if lc_fit(pts, ys, {"H": fH}) is None:
            continue
        if not any(F2(x) != F2old(x) for x in hidden if F2(x) is not None):
            continue                                   # F2 built on H1 must be wrong somewhere
        g2 = (c, pts)
        break
    else:
        return None
    c2 = g2[0]
    F2 = lc_fn(c2, {"P": fT}); F2old = lc_fn(c2, {"P": fH})
    g3_t, g3_fit = X._lit(L["t2"]), [x for x in L["fit"]["2"]]
    for _ in range(300):
        c4 = L10.rand_lc(r, r.choice((2, 3)))
        if not L10.p_inner(c4):
            continue
        F4 = lc_fn(c4, {"P": F2}); F4old = lc_fn(c4, {"P": F2old})
        cand = list(dict.fromkeys(FAM.inputs(dom, "fit23", r) + list(range(0, 60))))
        bad = [x for x in cand if F4(x) is not None and F4(x) != F4old(x)]
        good = [x for x in cand if F4(x) is not None and x not in bad]
        if len(bad) < 3 or len(good) < 10:
            continue
        pts = bad[:4] + good[:12]
        ys = [F4(x) for x in pts]
        if len(set(ys)) < 3 or L10.fit_l2(pts, ys) is not None:
            continue
        if L10.fit_c1(pts, ys, F2old) is not None or L10.fit_c1(pts, ys, fT) is not None:
            continue
        if lc_fit(pts, ys, {"T": fT}) is not None or lc_fit(pts, ys, {"F": F2old}) is not None:
            continue
        if lc_fit(pts, ys, {"F": F2}) is None:
            continue
        return {"T1": L["T1"], "H1": L["H1"], "c2": repr(c2), "t3": L["t2"], "c4": repr(c4),
                "fit": {"1": fit1, "2": g2[1], "3": g3_fit, "4": pts}}
    return None


def build_S3():
    loop3.set_dom("nat"); X.STREAMS = X.LISTS = None
    r = random.Random("AR11-S3")
    hidden = FAM.inputs("nat", "hidden", random.Random("AR11-S3-hidden"))
    got, tries = [], 0
    while len(got) < 4 and tries < 3000:
        tries += 1
        Ln = lineage_S3(r, hidden)
        if Ln is not None:
            got.append(Ln)
            print("S3", len(got), tries, Ln["T1"], "H1", Ln["H1"], Ln["c2"], Ln["c4"], flush=True)
    os.makedirs(OUT, exist_ok=True)
    json.dump({"seed": "AR11-S3", "tries": tries, "lineages": got}, open(os.path.join(OUT, "families_S3.json"), "w"), indent=1)


def tasks_S2(T):
    import l3ar10_lineages as M
    path = os.path.join(OUT, "families_S2.json")
    data = json.load(open(path))
    out = []
    for dom, D in data["towers"].items():
        loop3.set_dom(dom)
        hidden = FAM.inputs(dom, "hidden", random.Random(f"AR11-S2-hidden/{dom}"))
        for i, tw in enumerate(D["towers"]):
            terms = [X._lit(t) for t in tw["terms"]]
            fns = []
            for g, t in enumerate(terms, 1):
                fns.append((lambda t: (lambda x: loop2.safe(t, x, [])))(t) if g == 1 else
                           (lambda t, ops: (lambda x: S7.lc_eval(t, x, ops)))(t, {"P": S7.lc_op(fns[-1])}))
            for g, f in enumerate(fns, 1):
                fit = [(M._tup(x), f(M._tup(x))) for x in tw["fit"][str(g)]]
                out.append(T(f"S2-{dom}-{i}-g{g}", dom, g, f, fit=lambda fit=fit: fit,
                             hidden=lambda ex, hidden=hidden: [x for x in hidden if x not in ex],
                             meta={"tower": i, "terms": tw["terms"][:g], "macro": []}))
    return out


def tasks_S3(T):
    data = json.load(open(os.path.join(OUT, "families_S3.json")))
    loop3.set_dom("nat")
    hidden = FAM.inputs("nat", "hidden", random.Random("AR11-S3-hidden"))
    out = []
    for i, Ln in enumerate(data["lineages"]):
        T1 = X._lit(Ln["T1"]); fT = L4.fn(T1)
        F2 = lc_fn(X._lit(Ln["c2"]), {"P": fT})
        F4 = lc_fn(X._lit(Ln["c4"]), {"P": F2})
        F3 = L4.comp(X._lit(Ln["t3"]), T1)
        for g, f in ((1, fT), (2, F2), (3, F3), (4, F4)):
            fit = [(x, f(x)) for x in Ln["fit"][str(g)]]
            out.append(T(f"S3-{i}-g{g}", "nat", g, f, fit=lambda fit=fit: fit,
                         hidden=lambda ex: [x for x in hidden if x not in ex],
                         meta={"lineage": i, "T1": Ln["T1"], "H1": Ln["H1"], "macro": []}))
    return out


if __name__ == "__main__":
    import sys
    if "S2" in sys.argv[1:]:
        build_S2()
    if "S3" in sys.argv[1:]:
        build_S3()
