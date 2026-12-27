"""AR10 C: task sets for composable acquired operations (contract results/L3/L3_AR10_CONTRACT.md).

TC  the AR9 track C tasks inside the harness (nat): generation 1 = G_a, G_b; generation 2 = the 8 pre-registered composites
    (same fit / hidden points as l3ar9_trackC.py).
S1  sealed tower lineages (generator fixed before any run; seed "AR10-S1"): per domain (nat, rel) 4 towers x 4 generations.
    g1: a random base law T1 (size 3) that the shortest-L2 learner identifies on the g1 fit data (equal to T1 on hidden).
    gn (n = 2..4): a random term of size 2..3 over the base operations plus P = the tower's g(n-1) law used as a unary
    operation, with P applied to a non-input subterm at least once; rejected if any L2 law (size <= 4) or any C1 law over
    P (size <= 3) fits the gn data, or if fewer than 3 distinct labels. Each generation needs the previous one as an
    operation: knowledge built on knowledge.
    meta["macro"] = the true previous-generation laws of every tower of the domain as library entries (the macro control:
    the same laws provided by a human instead of acquired).
Usage: python3 l3ar10_lineages.py  -> results/L3/ar10/families_S1.json"""
import json, os, random, sys
import loop2, loop3
import l3s5_axiom as X, l3s7_axiom as S7
import l3ar_families as FAM

HERE = os.path.dirname(os.path.abspath(__file__))
TOWERS, GENS = 4, 4


def opname(dom, i, g):
    return f"lib:lib:m-{dom}-{i}-g{g}"


def law_spec(dom, i, g, terms):
    """the true law of tower i, generation g as a library spec (g1 L2, gn LC over the g(n-1) law)"""
    if g == 1:
        return {"form": "L2", "t": repr(terms[0]), "size": FAM.tsize(terms[0])}
    t = repr(terms[g - 1]).replace("'P'", repr(opname(dom, i, g - 1)))
    return {"form": "LC", "t": t, "size": FAM.tsize(terms[g - 1]), "ops": {opname(dom, i, g - 1): law_spec(dom, i, g - 1, terms)}}


def fit_l2(xs, ys, k=4):
    n = len(ys)
    for t, s, v in X.enum_terms([("x", tuple(xs))], lambda t, i: X.ev_x(t, xs[i]), k):
        if v[:n] == tuple(ys):
            return t
    return None


def fit_c1(xs, ys, z, k=3):
    zs = tuple(z(x) for x in xs)
    if any(v is None for v in zs):
        return None
    for t, s, v in X.enum_terms([("u", tuple(xs)), ("r", zs)], lambda t, i: X.ev_xr(t, xs[i], zs[i]), k):
        if v == tuple(ys) and t not in ("u", "x"):
            return t
    return None


def rand_lc(r, size):
    U, B = list(loop2.UNARY) + ["P", "P"], list(loop2.BINARY)

    def build(s):
        if s == 0:
            return "x"
        if s == 1 or r.random() < 0.5:
            return (r.choice(U), build(s - 1))
        a = r.randrange(0, s)
        return (r.choice(B), build(a), build(s - 1 - a))
    return build(size)


def p_inner(t):
    """P applied to a non-input subterm somewhere"""
    if isinstance(t, str):
        return False
    if t[0] == "P" and t[1] != "x":
        return True
    return any(p_inner(a) for a in t[1:])


def tower(dom, r, hidden):
    fit1 = FAM.inputs(dom, "fit23", r)
    T1 = FAM.rand_term(r, ["x"], 3, need="x")
    if T1 is None:
        return None
    f1 = lambda x: loop2.safe(T1, x, [])
    ys = [f1(x) for x in fit1]
    if any(y is None for y in ys) or len(set(map(repr, ys))) < 3:
        return None
    H = fit_l2(fit1, ys)
    if H is None or any(loop2.safe(H, x, []) != f1(x) for x in hidden):
        return None                                    # the learner would not identify T1 from the g1 data
    terms, fns, fits = [T1], [f1], {1: fit1}
    for g in range(2, GENS + 1):
        P = fns[-1]
        found = None
        for _ in range(400):
            t = rand_lc(r, r.choice((2, 3)))
            if not p_inner(t):
                continue
            ops = {"P": S7.lc_op(P)}
            f = (lambda t, ops: (lambda x: S7.lc_eval(t, x, ops)))(t, ops)
            fit = FAM.inputs(dom, "fit23", r)
            ys = [f(x) for x in fit]
            if any(y is None for y in ys) or len(set(map(repr, ys))) < 3:
                continue
            if sum(f(x) is not None for x in hidden) < len(hidden) // 2:
                continue
            if fit_l2(fit, ys) is not None or fit_c1(fit, ys, P) is not None:
                continue
            found = (t, f, fit)
            break
        if found is None:
            return None
        terms.append(found[0]); fns.append(found[1]); fits[g] = found[2]
    return terms, fits


def build_S1():
    out = {"seed": "AR10-S1", "towers": {}}
    for dom in ("nat", "rel"):
        loop3.set_dom(dom); X.STREAMS = X.LISTS = None
        r = random.Random(f"AR10-S1/{dom}")
        hidden = FAM.inputs(dom, "hidden", random.Random(f"AR10-S1-hidden/{dom}"))
        got, tries = [], 0
        while len(got) < TOWERS and tries < 4000:
            tries += 1
            tw = tower(dom, r, hidden)
            if tw is None:
                continue
            terms, fits = tw
            got.append({"terms": [repr(t) for t in terms],
                        "fit": {str(g): [list(x) if isinstance(x, tuple) else x for x in fits[g]] for g in fits}})
            print(dom, len(got), tries, [repr(t) for t in terms], flush=True)
        out["towers"][dom] = {"tries": tries, "towers": got}
    os.makedirs(os.path.join(HERE, "results/L3/ar10"), exist_ok=True)
    json.dump(out, open(os.path.join(HERE, "results/L3/ar10/families_S1.json"), "w"), indent=1)


def _tup(x):
    return tuple(_tup(a) for a in x) if isinstance(x, list) else x


def tasks_S1(T):
    data = json.load(open(os.path.join(HERE, "results/L3/ar10/families_S1.json")))
    out = []
    for dom, D in data["towers"].items():
        loop3.set_dom(dom)
        hidden = FAM.inputs(dom, "hidden", random.Random(f"AR10-S1-hidden/{dom}"))
        Ts = [[X._lit(t) for t in tw["terms"]] for tw in D["towers"]]
        for i, (tw, terms) in enumerate(zip(D["towers"], Ts)):
            fns = []
            for g, t in enumerate(terms, 1):
                if g == 1:
                    fns.append((lambda t: (lambda x: loop2.safe(t, x, [])))(t))
                else:
                    fns.append((lambda t, ops: (lambda x: S7.lc_eval(t, x, ops)))(t, {"P": S7.lc_op(fns[-1])}))
            for g, f in enumerate(fns, 1):
                fit = [(_tup(x), f(_tup(x))) for x in tw["fit"][str(g)]]
                macro = [] if g == 1 else [{"id": f"m-{dom}-{j}-g{g - 1}", "spec": law_spec(dom, j, g - 1, Ts[j])}
                                            for j in range(len(Ts))]
                out.append(T(f"S1-{dom}-{i}-g{g}", dom, g, f, fit=lambda fit=fit: fit,
                             hidden=lambda ex, hidden=hidden: [x for x in hidden if x not in ex],
                             meta={"tower": i, "terms": tw["terms"][:g], "macro": macro}))
    return out


def tasks_TC(T):
    import l3ar9_trackC as C
    loop3.set_dom("nat")
    rng = random.Random(C.SEED)
    out = []
    A, B = C.GEN1["G_a"], C.GEN1["G_b"]
    for name, f in C.GEN1.items():
        xs = C.points(rng, C.FIT_N, 0, 30); hx = C.points(rng, C.HIDDEN_N, 30, 200)
        out.append(T(f"TC-{name}-g1", "nat", 1, f, fit=lambda xs=xs, f=f: [(x, f(x)) for x in xs],
                     hidden=lambda ex, hx=hx: [x for x in hx if x not in ex], meta={"type": "gen1", "macro": []}))
    macro = [{"id": "m-Ga", "spec": {"form": "L2", "t": "('inc', ('add', 'x', ('sq', 'x')))", "size": 3}},
             {"id": "m-Gb", "spec": {"form": "L2", "t": "('half', ('add', 'x', ('sq', 'x')))", "size": 3}}]
    for name, f in C.COMPOSITES.items():
        xs = C.points(rng, C.FIT_N, 0, 25); hx = C.points(rng, C.HIDDEN_N, 25, 120)
        g = (lambda f: (lambda x: f(x, A, B)))(f)
        out.append(T(f"TC-{name}-g2", "nat", 2, g, fit=lambda xs=xs, g=g: [(x, g(x)) for x in xs],
                     hidden=lambda ex, hx=hx: [x for x in hx if x not in ex], meta={"type": "composite", "macro": macro}))
    return out


if __name__ == "__main__":
    build_S1()
