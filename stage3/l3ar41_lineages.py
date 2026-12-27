"""AR41 independent multi-generation knowledge-maintenance lineages (contract results/L3/L3_AR41_CONTRACT.md).

Set S4 (nat, seed "AR41-S4", hidden seed "AR41-S4-hidden"). Built once before any run; frozen with the contract.
The generator defines SITUATIONS only (what the data contains); it never checks how any engine does on them.

  A  path change      g1 wrong shortest law H1 (true T1, 6 points); g2 = LC over the g1 law on points where H1 and T1
                      agree; g3 = t(x, T1(x)) with >=3 points where H1 != T1 AND the whole g3 function is an L2 term
                      (size <= 4): a memory-free path explains g3; g4 = LC over the true g2 on points where the g2
                      built on H1 is wrong.
  R  revise path      as A, but g3 is not explained by any L2 term (<= 4): only a relation over a memory does.
  D  deep chain       g1 wrong; g2 = LC over g1 law (H1 = T1 on its points); g3 = LC over the g2 law (old = true on
                      its points); g4 = revision trigger over T1 (not L2); g5 = LC over the true g3 where the chain
                      built on H1 is wrong (the revision must travel two dependency levels).
  XT  tool use         a second lineage Q depends on lineage P's stored H1 as a FUNCTION that is right for Q: Q's g2
                      truth is an LC over H1 itself, with >=3 points where the same LC over T1 differs; Q's g4 = LC over
                      Q's g2 law where the T1-built version is wrong. P's H1 gets refuted (P's g3); Q must keep it.
  XR  cross relink     Q's g2 truth is an LC over P's TRUE T1, on points where H1 and T1 give the same value (only H1 is
                      in memory at g2); Q's g4 = LC over the true Q-g2 where the H1-built version is wrong. P's
                      revision must reach Q.
  E  insufficient     g1 law correct (the truth is the shortest law the learner stores from the 6 g1 points); g3 = t(x, G2(x))
     ground          for an alternative G2 that agrees with the g1 data but differs inside the g1 scale (not L2 <= 4; not a relation over T1); g4 = LC over the
                      true T1 where the G2-built version differs. g3 is not evidence against g1's law; a revision of
                      g1 to G2 is a false revision.
P for XT/XR lineages i = 0..3: R lineage i for i < 2, A lineage i for i >= 2 (P's revision happens in P's g3).
Usage: python3 l3ar41_lineages.py  -> results/L3/ar41/families_S4.json"""
import json, os, random
import loop2, loop3
import l3s5_axiom as X
import l3ar_families as FAM, l3ar4_lineages as L4, l3ar10_lineages as L10, l3ar11_lineages as L11

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results/L3/ar41")
SEED, PER = "AR41-S4", 4
TYPES = ("A", "R", "D", "E", "XT", "XR")


def _distinct(ys):
    return len(set(map(repr, ys))) >= 3 and all(y is not None for y in ys)


def g_lc(r, fnew, fold, hidden, same, k=(2, 3)):
    """an LC over P; same=True: fit points where P=fnew and P=fold give the same value (the stored law cannot be told
    apart); same=False: >=3 fit points where they differ. Truth = LC over fnew. The learner can express it over fold
    (same=True) or over fnew (same=False)."""
    for _ in range(300):
        c = L10.rand_lc(r, r.choice(k))
        if not L10.p_inner(c):
            continue
        Fn, Fo = L11.lc_fn(c, {"P": fnew}), L11.lc_fn(c, {"P": fold})
        cand = list(dict.fromkeys(FAM.inputs("nat", "fit23", r) + list(range(0, 60))))
        if same:
            pts = [x for x in cand if Fn(x) is not None and Fn(x) == Fo(x)][:16]
            if len(pts) < 12:
                continue
        else:
            bad = [x for x in cand if Fn(x) is not None and Fo(x) != Fn(x)]
            good = [x for x in cand if Fn(x) is not None and x not in bad]
            if len(bad) < 3 or len(good) < 10:
                continue
            pts = bad[:4] + good[:12]
        ys = [Fn(x) for x in pts]
        if not _distinct(ys) or L10.fit_l2(pts, ys) is not None:
            continue
        if L10.fit_c1(pts, ys, fold) is not None or L10.fit_c1(pts, ys, fnew) is not None:
            continue
        if L11.lc_fit(pts, ys, {"H": fold if same else fnew}) is None:
            continue
        if not any(Fn(x) != Fo(x) for x in hidden if Fn(x) is not None):
            continue
        return c, pts, Fn, Fo
    return None


def g_trigger(r, Tt, Ht, path):
    """g3 = t(x, T(x)), fit = 13 ordinary + >=3 points where H != T; path: the function is an L2 term (<= 4) equal to it
    on every hidden point; else: no L2 term (<= 4) fits."""
    fT, fH = L4.fn(Tt), L4.fn(Ht)
    within = list(range(0, 200))
    diff = [x for x in within if fT(x) is not None and fH(x) != fT(x)]
    if len(diff) < 3:
        return None
    for _ in range(400):
        t = FAM.rand_term(r, ["u", "r"], r.choice((1, 2)), need="r")
        f = L4.comp(t, Tt)
        fit = FAM.inputs("nat", "fit23", r)[:13]
        fit = fit + r.sample([x for x in diff if x not in fit], min(3, len([x for x in diff if x not in fit])))
        ys = [f(x) for x in fit]
        if not _distinct(ys) or not L4.c1_fits(fit, ys, fT) or L4.c1_fits(fit, ys, fH):
            continue
        l2 = L10.fit_l2(fit, ys)
        if path:
            if l2 is None:
                continue
            hid = FAM.inputs("nat", "hidden", random.Random(SEED + "-hidden"))
            g = L4.fn(l2)
            if any(g(x) != f(x) for x in hid if f(x) is not None):
                continue
        elif l2 is not None:
            continue
        return t, fit, f
    return None


def base(r, typ):
    L = L4.make("nat", typ, r)
    if L is None:
        return None
    return L, X._lit(L["T1"]), X._lit(L["H1"])


def lineage(r, typ, hidden, P=None):
    if typ in ("A", "R", "D"):
        b = base(r, "wrong")
        if b is None:
            return None
        L, T1, H1 = b
        fT, fH = L4.fn(T1), L4.fn(H1)
        g2 = g_lc(r, fT, fH, hidden, same=True)
        if g2 is None:
            return None
        c2, p2, F2, F2o = g2
        G = {"1": {"kind": "base", "t": L["T1"], "fit": L["fit"]["1"]},
             "2": {"kind": "lc", "t": repr(c2), "over": "1", "fit": p2}}
        if typ == "D":
            g3 = g_lc(r, F2, F2o, hidden, same=True)
            if g3 is None:
                return None
            c3, p3, F3, F3o = g3
            tr = g_trigger(r, T1, H1, path=False)
            if tr is None:
                return None
            g5 = g_lc(r, F3, F3o, hidden, same=False)
            if g5 is None:
                return None
            G["3"] = {"kind": "lc", "t": repr(c3), "over": "2", "fit": p3}
            G["4"] = {"kind": "c1", "t": repr(tr[0]), "over": "T1", "fit": tr[1]}
            G["5"] = {"kind": "lc", "t": repr(g5[0]), "over": "3", "fit": g5[1]}
        else:
            tr = g_trigger(r, T1, H1, path=(typ == "A"))
            if tr is None:
                return None
            g4 = g_lc(r, F2, F2o, hidden, same=False)
            if g4 is None:
                return None
            G["3"] = {"kind": "c1", "t": repr(tr[0]), "over": "T1", "fit": tr[1]}
            G["4"] = {"kind": "lc", "t": repr(g4[0]), "over": "2", "fit": g4[1]}
        return {"type": typ, "T1": L["T1"], "H1": L["H1"], "gens": G}
    if typ == "E":
        b = base(r, "wrong")                                    # the stored shortest law H1 IS the truth here;
        if b is None:                                           # its alternative T1 (same g1 data) becomes G2
            return None
        L, G2, T1 = b
        L = dict(L, T1=repr(T1), H1=repr(T1))
        tr = g_trigger(r, G2, T1, path=False)                   # relation over G2, not over T1, not L2
        if tr is None:
            return None
        g4 = g_lc(r, L4.fn(T1), L4.fn(G2), hidden, same=False)
        if g4 is None:
            return None
        return {"type": "E", "T1": L["T1"], "H1": L["H1"], "G2": repr(G2),
                "gens": {"1": {"kind": "base", "t": L["T1"], "fit": L["fit"]["1"]},
                         "3": {"kind": "c1", "t": repr(tr[0]), "over": "G2", "fit": tr[1]},
                         "4": {"kind": "lc", "t": repr(g4[0]), "over": "T1", "fit": g4[1]}}}
    # XT / XR: Q over lineage P (dict with T1, H1)
    T1, H1 = X._lit(P["T1"]), X._lit(P["H1"])
    fT, fH = L4.fn(T1), L4.fn(H1)
    if typ == "XT":
        g2 = g_lc(r, fH, fT, hidden, same=False)                # truth over H1; >=3 points where over T1 differs
        over2 = "P.H1"
    else:
        g2 = g_lc(r, fT, fH, hidden, same=True)                 # truth over T1; H1 gives the same on the points
        over2 = "P.T1"
    if g2 is None:
        return None
    c2, p2, F2, F2o = g2
    g4 = g_lc(r, F2, F2o, hidden, same=False)
    if g4 is None:
        return None
    return {"type": typ, "P": P["name"], "T1": P["T1"], "H1": P["H1"],
            "gens": {"2": {"kind": "lc", "t": repr(c2), "over": over2, "fit": p2},
                     "4": {"kind": "lc", "t": repr(g4[0]), "over": "2", "fit": g4[1]}}}


def functions(Ln):
    """{generation: true function}"""
    T1 = X._lit(Ln["T1"]); H1 = X._lit(Ln["H1"])
    ref = {"T1": L4.fn(T1), "P.T1": L4.fn(T1), "P.H1": L4.fn(H1)}
    if "G2" in Ln:
        ref["G2"] = L4.fn(X._lit(Ln["G2"]))
    out = {}
    for g in sorted(Ln["gens"], key=int):
        d = Ln["gens"][g]; t = X._lit(d["t"])
        if d["kind"] == "base":
            out[g] = L4.fn(t)
        elif d["kind"] == "c1":
            out[g] = L4.comp(t, X._lit(Ln["G2"]) if d["over"] == "G2" else T1)
        else:
            out[g] = L11.lc_fn(t, {"P": out[d["over"]] if d["over"] in out else ref[d["over"]]})
        ref[g] = out[g]
    return out


def build():
    loop3.set_dom("nat"); X.STREAMS = X.LISTS = None
    hidden = FAM.inputs("nat", "hidden", random.Random(SEED + "-hidden"))
    got, tries = {t: [] for t in TYPES}, {}
    for typ in TYPES:
        r = random.Random(f"{SEED}/{typ}")
        k = 0
        while len(got[typ]) < PER and k < 6000:
            k += 1
            i = len(got[typ])
            P = None
            if typ in ("XT", "XR"):
                P = got["R"][i] if i < 2 else got["A"][i]
            Ln = lineage(r, typ, hidden, P)
            if Ln is not None:
                Ln["name"] = f"S4-{typ}{i}"
                got[typ].append(Ln)
                print(typ, i, k, Ln["T1"], "H1", Ln["H1"], flush=True)
        tries[typ] = k
    os.makedirs(OUT, exist_ok=True)
    json.dump({"seed": SEED, "tries": tries, "lineages": [L for t in TYPES for L in got[t]]},
              open(os.path.join(OUT, "families_S4.json"), "w"), indent=1)


def tasks_S4(T):
    data = json.load(open(os.path.join(OUT, "families_S4.json")))
    loop3.set_dom("nat")
    hidden = FAM.inputs("nat", "hidden", random.Random(SEED + "-hidden"))
    out = []
    for Ln in data["lineages"]:
        F = functions(Ln)
        for g, f in F.items():
            fit = [(x, f(x)) for x in Ln["gens"][g]["fit"]]
            out.append(T(f"{Ln['name']}-g{g}", "nat", int(g), f, fit=lambda fit=fit: fit,
                         hidden=lambda ex: [x for x in hidden if x not in ex],
                         meta={"lineage": Ln["name"], "type": Ln["type"], "T1": Ln["T1"], "H1": Ln["H1"],
                               "P": Ln.get("P"), "G2": Ln.get("G2"), "macro": []}))
    return out


if __name__ == "__main__":
    build()
