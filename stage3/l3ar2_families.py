"""AR2 development lineages (evaluator side; never imported by a worker). Claude-made, NOT independent evaluation data.
T1 = b(S1, C): C is a rarely active component. Lineage types (contract results/L3/L3_AR2_CONTRACT.md section 2):
  wrong    gen1 evidence: 16 wide-distribution inputs where C is inactive (T1 = S1 there), while inside that scale
           T1 != S1 somewhere -> a memory S1 is wrong within its own scale
  scope    gen1 evidence: complete small scale (nat 0..15, rel n<=2) where T1 = S1; T1 != S1 beyond
  correct  gen1 evidence: 16 wide inputs including C active
  unneeded as correct, but gen2/gen3 targets are explained by L2 <= 4 without memory
gen2 T2 = t2(u, T1), gen3 T3 = t3(u, T2), t2/t3 size 1-2 containing r. Pre-run checks are exhaustive enumerations
(composed vectors) whose completeness is recorded; a failed larger-grammar fit within its cap is NOT a proof beyond it.
Usage: python3 l3ar2_families.py FAMILY -> results/L3/ar2/families_FAMILY.json"""
import json, random, sys
import loop2, loop3, l3s5_axiom as X
import l3ar_families as F

X.COMPOSE = True
TYPES = ("wrong", "scope", "correct", "unneeded")
PER = 3
MAXTRIES = int(sys.argv[2]) if len(sys.argv) > 2 else 60000


def wide(dom, r, k=200):
    if dom == "rel":
        return list(dict.fromkeys(F.rel_rand(r, r.choice((2, 3, 4, 5))) for _ in range(k)))
    return list(dict.fromkeys([0, 1, 2] + [r.randrange(3, 200) for _ in range(k)]))


def small(dom):
    return [(n, m) for n in (1, 2) for m in range(1 << (n * n))] if dom == "rel" else list(range(16))


def scale(dom, x):
    return x[0] if dom == "rel" else x


def fits(leaves, ys, k, cap, need_r=False):
    """(found, complete): complete = the enumeration ended before the cap"""
    n = 0
    names = [nm for nm, _ in leaves]
    P = len(leaves[0][1])
    ev = (lambda t, i: X.ev_x(t, leaves[0][1][i])) if len(leaves) == 1 else (lambda t, i: X.ev_xr(t, leaves[0][1][i], leaves[1][1][i]))
    for t, s, v in X.enum_terms(leaves, ev, k, cap=cap):
        n += 1
        if v == ys and (not need_r or "'r'" in repr(t)):
            return True, True
    return False, n < cap


def lineage(dom, r, typ):
    S1 = F.rand_term(r, ["x"], r.choice((1, 2)), need="x")
    C = F.rand_term(r, ["x"], r.choice((1, 2)), need="x")
    if S1 is None or C is None:
        return None
    b = r.choice(list(loop2.BINARY))
    T1 = (b, S1, C)
    f1 = lambda x: F.ev1(T1, x)
    s1 = lambda x: F.ev1(S1, x)
    W = wide(dom, r)
    hidden = F.inputs(dom, "hidden", r)
    same = [x for x in W if f1(x) is not None and f1(x) == s1(x)]
    diff = [x for x in W if f1(x) is not None and s1(x) is not None and f1(x) != s1(x)]
    if len(same) < 16 or len(diff) < 8:
        return None
    if typ == "wrong":
        ev = r.sample(same, 16)
        m = max(scale(dom, x) for x in ev)
        if not any(scale(dom, x) <= m for x in diff):
            return None
    elif typ == "scope":
        ev = small(dom)
        if any(f1(x) is None or f1(x) != s1(x) for x in ev):
            return None
    else:
        ev = r.sample(same, 10) + r.sample(diff, 6)
    y1 = tuple(f1(x) for x in ev)
    if len(set(y1)) < 3:
        return None
    if typ in ("wrong", "scope") and tuple(s1(x) for x in ev) != y1:
        return None
    fit2, fit3 = r.sample(W, 16), r.sample(W, 16)
    t2 = F.rand_term(r, ["u", "r"], r.choice((1, 2)))
    t3 = F.rand_term(r, ["u", "r"], r.choice((1, 2)))
    if t2 is None or t3 is None:
        return None
    f2 = lambda x: (lambda v: None if v is None else F.ev2(t2, x, v))(f1(x))
    f3 = lambda x: (lambda v: None if v is None else F.ev2(t3, x, v))(f2(x))
    y2, y3 = tuple(f2(x) for x in fit2), tuple(f3(x) for x in fit3)
    if any(v is None for v in y2 + y3) or len(set(y2)) < 3 or len(set(y3)) < 3:
        return None
    defined = [x for x in hidden if f3(x) is not None]
    if len(defined) < len(hidden) // 2:
        return None
    l2_2 = fits([("x", tuple(fit2))], y2, 4, 400000)
    l2_3 = fits([("x", tuple(fit3))], y3, 4, 400000)
    chk = {"L2<=4 gen2": l2_2, "L2<=4 gen3": l2_3}
    if typ == "unneeded":
        if not (l2_2[0] and l2_3[0]):
            return None
    else:
        if l2_2[0] or l2_3[0]:
            return None
        if typ in ("wrong", "scope"):
            rs = tuple(s1(x) for x in fit2)
            if all(v is not None for v in rs):
                c = fits([("u", tuple(fit2)), ("r", rs)], y2, 3, 200000, need_r=True)
                chk["C1<=3 over S1 gen2"] = c
                if c[0]:
                    return None
        r1 = tuple(f1(x) for x in fit3)
        c3 = fits([("u", tuple(fit3)), ("r", r1)], y3, 3, 200000, need_r=True)
        chk["C1<=3 over T1 gen3"] = c3
        if c3[0]:
            return None
    return {"type": typ, "T1": repr(T1), "S1": repr(S1), "C": repr(C), "t2": repr(t2), "t3": repr(t3),
            "fit": {"1": ev, "2": fit2, "3": fit3}, "checks": {k: {"found": v[0], "complete": v[1]} for k, v in chk.items()}}


def main(fam):
    dom = {"D1": "rel", "D2": "nat"}[fam]
    loop3.set_dom(dom)
    r = random.Random(f"AR2-dev-2026-12-13/{fam}")
    got, tries = {t: [] for t in TYPES}, 0
    while any(len(v) < PER for v in got.values()) and tries < MAXTRIES:
        tries += 1
        typ = [t for t in TYPES if len(got[t]) < PER][tries % len([t for t in TYPES if len(got[t]) < PER])]
        try:
            L = lineage(dom, r, typ)
        except (MemoryError, RecursionError, OverflowError):
            L = None
        if L:
            got[typ].append(L); print(fam, typ, L["T1"], "| S1", L["S1"], "| t2", L["t2"], "| t3", L["t3"], flush=True)
    out = {"seed": "AR2-dev-2026-12-13", "family": fam, "domain": dom, "tries": tries,
           "lineages": [L for t in TYPES for L in got[t]]}
    json.dump(out, open(f"results/L3/ar2/families_{fam}.json", "w"), indent=1)
    print(fam, "tries", tries, {k: len(v) for k, v in got.items()})


if __name__ == "__main__":
    main(sys.argv[1])
