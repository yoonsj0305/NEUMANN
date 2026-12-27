"""AR4 C: revision lineages in which a wrong memory is *needed* to be revised (contract amendment 2).
Types (per domain nat / rel, 3 lineages each):
- wrong:   g1 data fit two laws; the shortest H1 (what a learner stores) differs from the true T1 inside the g1 scale.
           g2 = t2(x, T1(x)) and g3 = t3(x, T1(x)) are explained by C1 over T1, not by C1 over H1, not by L2 alone.
- scope:   same, but H1 = T1 on every input up to the g1 scale and they differ only beyond; g2/g3 use larger inputs.
- correct: H1 = T1 (unique on the semantic key); g2/g3 explained by C1 over H1, not by L2 alone.
- unneeded: H1 = T1; g2/g3 are plain L2 laws (memory not needed).
All properties are checked with the exact enumerator (L2 depth 4, C1 depth 3) the system itself uses.
Usage: python3 l3ar4_lineages.py  -> results/L3/ar4/families_R1.json (nat), families_R2.json (rel)"""
import json, random, sys
import loop2, loop3, l3_learn
import l3s5_axiom as X, l3s7_axiom as S7, l3s13_axiom as K13, l3s15_axiom as C15
import l3ar_families as FAM

X.COMPOSE = True
PER_TYPE = 3


def ev2(t, x, v):
    return l3_learn.ev2(t, x, v)


def pool(dom, xs, m=8):
    p = sorted(set(C15.low(dom)) | set(K13.candidates(dom, xs)), key=repr)
    p = [q for q in p if q not in set(xs)]
    return random.Random(15).sample(p, min(96, len(p)))[:m]


def l2_classes(P, ys):
    n = len(ys)
    return [(t, s, v) for t, s, v in X.enum_terms([("x", tuple(P))], lambda t, i: X.ev_x(t, P[i]), 4) if v[:n] == tuple(ys)]


def c1_fits(xs, ys, concept):
    zs = tuple(concept(x) for x in xs)
    if any(z is None for z in zs):
        return False
    for t, s, v in X.enum_terms([("u", tuple(xs)), ("r", zs)], lambda t, i: X.ev_xr(t, xs[i], zs[i]), 3):
        if v == tuple(ys) and t not in ("u", "x"):
            return True
    return False


def fn(t):
    return lambda x: loop2.safe(t, x, [])


def comp(t2, T1):
    f1 = fn(T1)
    return lambda x: (lambda v: None if v is None else ev2(t2, x, v))(f1(x))


def make(dom, typ, r):
    fit1 = FAM.inputs(dom, "fit1", r)[:6]                   # g1 evidence underdetermines the law (6 points)
    T1 = FAM.rand_term(r, ["x"], 3, need="x")
    f1 = fn(T1)
    ys1 = [f1(x) for x in fit1]
    if any(y is None for y in ys1):
        return None
    U = pool(dom, fit1)
    within = FAM.inputs(dom, "within", r)
    hidden = FAM.inputs(dom, "hidden", random.Random(7))
    extra = [w for w in within if w not in fit1]
    extra = random.Random(3).sample(extra, min(24, len(extra)))
    cls = sorted(l2_classes(fit1 + U + extra, ys1), key=lambda c: S7.LT({"form": "L2", "t": X._r(c[0]), "size": c[1]}, 2))
    if not cls:
        return None
    H1 = cls[0][0]
    hf = fn(H1)
    m1 = max(K13.scale(x) for x in fit1)
    if typ in ("wrong", "scope"):
        # the true law is another class consistent with the same g1 data (the learner stores the shortest, H1)
        alts = [c[0] for c in cls[1:] if X._r(c[0]) != X._r(H1)]
        r.shuffle(alts)
        T1 = None
        for a in alts[:40]:
            af = fn(a)
            dw = [x for x in within if K13.scale(x) <= m1 and hf(x) != af(x)]
            dh = [x for x in hidden if hf(x) != af(x)]
            if any(af(x) is None for x in fit1 + within[:50]):
                continue
            if (typ == "wrong" and dw) or (typ == "scope" and not dw and [x for x in dh if K13.scale(x) > m1]):
                T1 = a
                break
        if T1 is None:
            return None
        f1 = fn(T1)
    diff_w = [x for x in within if K13.scale(x) <= m1 and hf(x) != f1(x)]
    diff_h = [x for x in hidden if hf(x) != f1(x)]
    if typ in ("correct", "unneeded"):
        if diff_h or len({c[2][len(fit1):len(fit1) + len(U)] for c in cls}) > 1:
            return None
    gens = {}
    for g in (2, 3):
        fit = FAM.inputs(dom, "fit23", r)
        if typ in ("wrong", "scope"):
            dpts = [x for x in (diff_w if typ == "wrong" else diff_h) if x not in fit]
            fit = fit[:13] + r.sample(dpts, min(3, len(dpts)))
        if typ == "unneeded":
            t = FAM.rand_term(r, ["x"], 3, need="x")
            f = fn(t)
        else:
            t = FAM.rand_term(r, ["u", "r"], 2, need="r")
            f = comp(t, T1)
        ys = [f(x) for x in fit]
        if any(y is None for y in ys) or len(set(map(repr, ys))) < 3:
            return None
        if typ != "unneeded":
            if l2_classes(fit, ys):                              # explainable without memory: not a memory lineage
                return None
            if not c1_fits(fit, ys, f1):
                return None
            if typ in ("wrong", "scope") and c1_fits(fit, ys, hf):
                return None
            if typ == "correct" and not c1_fits(fit, ys, hf):
                return None
        gens[g] = (t, fit)
    return {"type": typ, "T1": repr(T1), "H1": repr(H1), "t2": repr(gens[2][0]), "t3": repr(gens[3][0]),
            "fit": {"1": [list(x) if isinstance(x, tuple) else x for x in fit1],
                    "2": [list(x) if isinstance(x, tuple) else x for x in gens[2][1]],
                    "3": [list(x) if isinstance(x, tuple) else x for x in gens[3][1]]},
            "within_disagreements": len(diff_w), "hidden_disagreements": len(diff_h)}


def main():
    for fam, dom in (("R1", "nat"), ("R2", "rel")):
        loop3.set_dom(dom)
        r = random.Random(f"AR4-lineages/{fam}")
        out, tries = [], {}
        for typ in ("wrong", "scope", "correct", "unneeded"):
            got = 0
            for k in range(40000):
                tries[typ] = k + 1
                L = make(dom, typ, r)
                if L is not None:
                    out.append(L); got += 1
                    print(fam, typ, got, k + 1, L["T1"], "H1", L["H1"], flush=True)
                    if got == PER_TYPE:
                        break
        json.dump({"seed": f"AR4-lineages/{fam}", "domain": dom, "tries": tries, "lineages": out},
                  open(f"results/L3/ar4/families_{fam}.json", "w"), indent=1)


if __name__ == "__main__":
    main()
