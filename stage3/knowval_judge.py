"""KNOWVAL judge (results/L3/KNOWVAL_CONTRACT.md; reads hidden terms, never imported by the engine side).
  python3 knowval_judge.py <dev|main> <dir> <cfg> [negative|positive]     prints the tables, writes <dir>/judgment_<cfg>.json
negative / positive are checks of this program: OWN replaced by its first shadow / related OWN items made to help always.
RELATED (l3pc_sepdata.shared): the i-th difference table of one task equals the j-th of the other (i, j in 0..2, not both 0) on
>= 20 consecutive terms with >= 4 distinct values. An item is related to a task if its source task is. INDIRECT: same component only."""
import collections, glob, json, math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
FS, JUDGED, GRID = (0.05, 0.15, 0.5, 1, 4), (0.15, 1), (0.05, 0.15, 0.5, 1)
B = 4000
MIND = {"unrelated": 0.5, "unrelated, task has a relative": 0.5, "unrelated, task has none": 0.5}      # %p; 3.0 for the related classes


def terms(kind):
    if kind == "dev":
        a, b = json.load(open(HERE + "/results/L3/ar58/streams.json")), json.load(open(HERE + "/results/L3/ar59/streams59.json"))
        return {s: {o["id"]: o["terms"][:30] for o in (b if s.endswith("59") else a)[s]} for s in ("REL", "UNREL", "REL59", "HID59", "UNREL59")}
    f, t = json.load(open(HERE + "/results/L3/sep/sep_fit.json")), json.load(open(HERE + "/results/L3/sep/sep_truth.json"))
    assert all(o["id"] == q["id"] for s in f for o, q in zip(f[s], t[s]))
    return {s: {o["id"]: o["fit"] + q["judged"] for o, q in zip(f[s], t[s])} for s in f}


def shared(D, minlen=20, distinct=4):
    idx, T = collections.defaultdict(list), {}
    for a, v in D.items():
        for i in range(3):
            T[a, i] = v
            for s in range(3):
                k = tuple(v[s:s + 12])
                if len(set(k)) >= distinct and min(v) >= 0:
                    idx[k].append((a, i, s))
            v = [y - x for x, y in zip(v, v[1:])]
    out = set()
    for g in idx.values():
        if len(g) < 2 or len(g) > 200:
            continue
        for x in range(len(g)):
            for y in range(x + 1, len(g)):
                (a, i, s), (b, j, t) = g[x], g[y]
                if a == b or (i, j) == (0, 0):
                    continue
                n = min(len(T[a, i]) - s, len(T[b, j]) - t)
                if n >= minlen and T[a, i][s:s + n] == T[b, j][t:t + n]:
                    out.add(frozenset((a, b)))
    return out


def comps(D, P):
    adj = collections.defaultdict(set)
    for p in P:
        a, b = p; adj[a].add(b); adj[b].add(a)
    c, n = {}, 0
    for x in D:
        if x in c: continue
        st = [x]
        while st:
            y = st.pop()
            if y in c: continue
            c[y] = n; st += adj[y]
        n += 1
    return c


def boot(cl, stats, seed=1):
    """percentile 95% intervals of several statistics of cluster-summed vectors, clusters resampled"""
    r = random.Random(seed); ks = sorted(cl); xs = {k: [] for k in stats}; m = len(next(iter(cl.values())))
    for _ in range(B):
        t = [0.0] * m
        for k in r.choices(ks, k=len(ks)):
            for j, v in enumerate(cl[k]): t[j] += v
        for k, g in stats.items():
            q = g(t)
            if q is not None: xs[k].append(q)
    return {k: (sorted(v)[int(.025 * len(v))], sorted(v)[max(0, int(.975 * len(v)) - 1)]) if len(v) > .5 * B else None for k, v in xs.items()}


def upper0(n):
    """one-sided 95% upper bound of a rate with 0 events; the three shadows of an offer are counted as one trial"""
    return 1 - 0.05 ** (1 / n) if n else 1.0


def passes(own, sh, n, mind, low=None):
    """a group's (low None) or the pooled condition on an offer rate. With shadow events: ratio >= 2. With none no ratio exists, so the
    absolute difference decides: at least mind (%p), and above the uncertainty of the zero (pooled: interval bound minus upper0 > 0)"""
    if not n: return False
    if sh > 0: return own >= 2 * sh
    return 100 * own / n >= mind and (own / n > upper0(n) if low is None else low > 0)


R4 = lambda x: None if x is None else round(x, 4)
CI = lambda x: None if x is None else [round(v, 4) for v in x]


def main(kind, d, cfg, check=None):
    TT = terms(kind); REL = {s: shared(D) for s, D in TT.items()}; C = {s: comps(D, REL[s]) for s, D in TT.items()}
    data = {}
    for p in glob.glob(os.path.join(d, f"*_{cfg}_*.json")):
        x = json.load(open(p))
        if "rows" in x: data[x["stream"], x["factor"]] = x
    streams = [s for s in TT if any((s, f) in data for f in FS)]
    link = [s for s in streams if (s.startswith("LINK") if kind == "main" else s in ("REL", "REL59", "HID59"))]; need = math.ceil(0.8 * len(link))
    K = next(iter(data.values())).get("k", 2.0e-7); ver = lambda s, i, r: "X" if r.get("unk") else "U" if r["p"] is None else "V" if r["p"] == TT[s][i][16:30] else "W"
    src = lambda c: c[1:].split("_")[0]; out = {"kind": kind, "cfg": cfg, "check": check, "streams": {s: len(TT[s]) for s in streams}, "group condition": f"{need} of {len(link)}"}
    for x in data.values():                                      # program checks only
        for r in x["rows"]:
            if check == "negative":
                r["OWN"] = r["SHADOW"][0]; r["one"] = [[c, sh[0] or o, sh, t] for c, o, sh, t in r["one"]]
            if check == "positive":
                r["one"] = [[c, dict(o, p=TT[x["stream"]][r["id"]][16:30], a=0) if frozenset((r["id"], src(c))) in REL[x["stream"]] else o, sh, t] for c, o, sh, t in r["one"]]

    # ================= A. value of single items (choice assumed): K1, K1n, K2
    A = {}
    CL = ("related", "related, not by the defining identity", "related, by the defining identity", "unrelated", "unrelated, task has a relative", "unrelated, task has none", "indirect")
    for f in JUDGED:
        S = {k: collections.defaultdict(lambda: [0.0] * 14) for k in CL}; per = {k: collections.defaultdict(lambda: [0.0] * 14) for k in CL}; oth = {k: [0, 0] for k in CL}; skipped = tot = 0
        for s in streams:
            for r in data[s, f]["rows"]:
                i = r["id"]; nk = ver(s, i, r["NONE"]); w0 = r["NONE"]["a"]; has = any(frozenset((i, src(c))) in REL[s] for c, *_ in r["one"])
                def h(z):
                    v = ver(s, i, z); return (v == "V" and nk != "V", v == "V" and nk == "V" and z["a"] < 0.5 * w0, v != "V" and nk == "V", v == "W" and nk != "W")
                for (c, o, sh, t), (idn, _) in zip(r["one"], r.get("ident") or [[None, None]] * len(r["one"])):
                    tot += 1
                    if any(z is None for z in sh): skipped += 1; continue
                    if frozenset((i, src(c))) in REL[s]: ks = ("related", "related, by the defining identity" if idn is not None else "related, not by the defining identity")
                    elif C[s][i] == C[s][src(c)]: ks = ("indirect",)
                    else: ks = ("unrelated", "unrelated, task has a relative" if has else "unrelated, task has none")
                    a, b = h(o), [h(z) for z in sh]; m = lambda j: sum(z[j] for z in b) / 3
                    v = [1, a[0], a[1], m(0), m(1), a[2], m(2), a[3], m(3), o["a"], sum(z["a"] for z in sh) / 3, w0, a[0] or a[1], sum(z[0] or z[1] for z in b) / 3]
                    for k in ks:
                        for q in (S[k][s, C[s][i]], per[k][s]):
                            for j, y in enumerate(v): q[j] += y
                        if t is not None: oth[k][0] += 1; g = h(t); oth[k][1] += g[0] or g[1]
        for k in CL:
            if not S[k]: continue
            t = [sum(c[j] for c in S[k].values()) for j in range(14)]; n = t[0]; own, shd = t[12], t[13]
            ci = boot(S[k], {"own": lambda t: t[12] / t[0] if t[0] else None, "shadow": lambda t: t[13] / t[0] if t[0] else None, "diff": lambda t: (t[12] - t[13]) / t[0] if t[0] else None, "ratio": lambda t: t[12] / t[13] if t[13] else None})
            zero = shd == 0; diff = (own - shd) / n; low = ci["diff"][0] - (upper0(n) if zero else 0)
            grp = {s: {"offers": int(v[0]), "own": int(v[12]), "shadow": round(v[13], 2), "met": passes(v[12], v[13], v[0], MIND.get(k, 3.0))} for s, v in per[k].items() if s in link}
            A[f, k] = {"offers": int(n), "task groups": len(S[k]), "own %": R4(100 * own / n), "own CI %": CI([100 * x for x in ci["own"]]), "shadow %": R4(100 * shd / n), "shadow CI %": CI([100 * x for x in ci["shadow"]]),
                       "shadow upper bound % if 0 events": R4(100 * upper0(n)) if zero else None, "difference %p": R4(100 * diff), "difference CI %p": CI([100 * x for x in ci["diff"]]), "difference lower bound used %p": R4(100 * low),
                       "ratio": None if zero else R4(own / shd), "ratio CI": None if zero else CI(ci["ratio"]), "newly solved % own/shadow": [R4(100 * t[1] / n), R4(100 * t[3] / n)], "halved % own/shadow": [R4(100 * t[2] / n), R4(100 * t[4] / n)],
                       "lost % own/shadow": [R4(100 * t[5] / n), R4(100 * t[6] / n)], "new wrong % own/shadow": [R4(100 * t[7] / n), R4(100 * t[8] / n)], "work vs none own/shadow": [R4(t[9] / t[11]), R4(t[10] / t[11])],
                       "other stream %": R4(100 * oth[k][1] / oth[k][0]) if oth[k][0] else None, "rate condition": passes(own, shd, n, MIND.get(k, 3.0), low), "ratio lower > 1": zero or (ci["ratio"] is not None and ci["ratio"][0] > 1), "by group": grp, "groups met": sum(g["met"] for g in grp.values())}
        out[f"offers without three shadows {20 * f:g}s"] = [skipped, tot]
    def crit(k, mind):
        x = {f: A.get((f, k)) for f in JUDGED}
        return {f"{20 * f:g}s": bool(a) and a["rate condition"] and a["ratio lower > 1"] and a["difference %p"] >= mind and a["difference lower bound used %p"] > 0 and a["groups met"] >= need for f, a in x.items()}
    K1, K1n, K2 = crit("related", 3.0), crit("related, not by the defining identity", 3.0), crit("unrelated", 0.5)
    out["A"] = {f"{20 * f:g}s {k}": v for (f, k), v in A.items()}

    # ================= B. the engine as it is, whole-stream life-cycle cost: K3
    ARM = ("NONE", "OWN", "SHADOW", "OTHER"); E = {}; Bt = {}
    for f in FS:
        if not all((s, f) in data for s in streams): continue
        cl, ps = collections.defaultdict(lambda: [0.0] * 8), collections.defaultdict(lambda: [0.0] * 8); led = {a: collections.Counter() for a in ARM}; life = {}
        for s in streams:
            x = data[s, f]; n = len(x["rows"]); bk = x.get("book") or {}; keep, reset = (bk.get(a, {}).get("other_cpu", 0.0) / K / n for a in ("ML", "MLRESET")); gen = (x["gen"].get("cpu", 0.0) / K / 3) / n
            for r in x["rows"]:
                i = r["id"]; g = {"NONE": [r["NONE"]], "OWN": [r["OWN"]], "SHADOW": r["SHADOW"], "OTHER": [r["OTHER"]]}
                extra = {"NONE": reset, "OWN": keep, "SHADOW": keep + gen, "OTHER": keep + x.get("other_acquisition_work", 0) / n}; v = []
                for a in ARM:
                    m = len(g[a]); w = sum(z["a"] + z.get("v", 0) for z in g[a]) / m; sol = sum(ver(s, i, z) == "V" for z in g[a]) / m; L = w + extra[a]
                    v += [sol, L]; led[a]["solved"] += sol; led[a]["search work"] += sum(z["a"] for z in g[a]) / m; led[a]["answer evaluation"] += sum(z.get("v", 0) for z in g[a]) / m
                    led[a]["opened by knowledge (activation)"] += sum(z.get("k", 0) for z in g[a]) / m; led[a]["form, register, keep / generate / acquire elsewhere"] += extra[a]; led[a]["total life cycle"] += L
                    for z in g[a]:
                        q = ver(s, i, z); led[a]["wrong"] += (q == "W") / m; led[a]["unknown"] += (q == "X") / m
                        if q != "V": led[a]["work on tasks not solved"] += z["a"] / m
                    if a != "NONE": led[a]["lost vs none"] += sum(ver(s, i, z) != "V" and ver(s, i, r["NONE"]) == "V" for z in g[a]) / m; led[a]["new wrong vs none"] += sum(ver(s, i, z) == "W" and ver(s, i, r["NONE"]) != "W" for z in g[a]) / m
                for q in (cl[s, C[s][i]], ps[s]):
                    for j, y in enumerate(v): q[j] += y
        E[f] = (cl, ps); t = [sum(c[j] for c in cl.values()) for j in range(8)]
        ci = boot(cl, {"own-shadow": lambda t: t[2] - t[4], "own-none": lambda t: t[2] - t[0], "cost own/shadow": lambda t: t[3] / t[5], "cost own/none": lambda t: t[3] / t[1]})
        Bt[f] = {"ledger (operation applications)": {a: {k: round(v, 2) for k, v in led[a].items()} for a in ARM}, "solved own - shadow": R4(t[2] - t[4]), "CI own-shadow": CI(ci["own-shadow"]), "solved own - none": R4(t[2] - t[0]), "CI own-none": CI(ci["own-none"]),
                 "life-cycle cost own/shadow": R4(t[3] / t[5]), "CI cost own/shadow": CI(ci["cost own/shadow"]), "life-cycle cost own/none": R4(t[3] / t[1]), "CI cost own/none": CI(ci["cost own/none"]),
                 "net benefit own vs none (CPU s equivalent)": R4((t[1] - t[3]) * K), "by group: solved own - shadow": {s: R4(ps[s][2] - ps[s][4]) for s in link}, "groups own > shadow": sum(ps[s][2] > ps[s][4] for s in link)}
    # cost to reach the solve count of NONE (protocol section 5): smallest grid budget that reaches it, life-cycle cost
    G = {}
    fs = [f for f in GRID if f in E]
    if all(f in E for f in GRID):
        def gain(sums, f, a):
            q = sums[f][0]; j = 2 * ARM.index(a)
            k = next((g for g in fs if sums[g][j] >= q - 1e-9), None)
            return None if k is None else (sums[f][1] / sums[k][j + 1], k)
        # the reset arm itself reaches its count at the smallest budget with that count
        tot = {f: [sum(c[j] for c in E[f][0].values()) for j in range(8)] for f in fs}
        r = random.Random(2); ks = sorted(set().union(*[set(E[f][0]) for f in fs])); xs = collections.defaultdict(list); z8 = [0.0] * 8
        for _ in range(B):
            pick = collections.Counter(r.choices(ks, k=len(ks))); sm = {f: [sum(m * E[f][0].get(k, z8)[j] for k, m in pick.items()) for j in range(4)] + [0] * 4 for f in fs}
            for f in JUDGED:
                g = gain(sm, f, "OWN"); xs[f].append(0.0 if g is None else g[0])
        for f in fs:
            for a in ARM[1:]:
                g = gain(tot, f, a); G[f"{a}: to solve {tot[f][0]:g} (NONE at {20 * f:g}s)"] = "not reached" if g is None else {"budget": 20 * g[1], "G_life": R4(g[0])}
        gci = {f: (sorted(xs[f])[int(.025 * B)], sorted(xs[f])[int(.975 * B) - 1]) for f in JUDGED}; out["G_life"] = G; out["G_life CI (OWN; 0 = not reached)"] = {f"{20 * f:g}s": CI(v) for f, v in gci.items()}
        gl = {f: gain(tot, f, "OWN") for f in JUDGED}
        K3b = {f"{20 * f:g}s": gl[f] is not None and gl[f][0] > 1 and gci[f][0] > 1 for f in JUDGED}
    else:
        K3b = {"": None}
    K3a = {f"{20 * f:g}s": f in Bt and Bt[f]["CI own-shadow"][0] > 0 and Bt[f]["life-cycle cost own/shadow"] <= 1.0 and Bt[f]["groups own > shadow"] >= need for f in JUDGED}
    out["B"] = {f"{20 * f:g}s": v for f, v in Bt.items()}

    # ================= C. ideal choice by the frozen labels (diagnosis, never an engine result): K4
    rel = {}
    for s in streams:
        p = os.path.join(d, f"REL_{s}_{cfg}.json")
        if os.path.exists(p): rel[s] = json.load(open(p))["budgets"]
    K4 = {"": None}; Ct = {}
    if len(rel) == len(streams):
        for f in GRID:
            if f not in E: continue
            cl = collections.defaultdict(lambda: [0.0] * 6); has = 0
            for s in streams:
                for r, x in zip(data[s, f]["rows"], rel[s][str(f)]):
                    i = r["id"]; assert x["id"] == i; has += x["n"] > 0
                    for j, y in enumerate([ver(s, i, r["NONE"]) == "V", r["NONE"]["a"], ver(s, i, r["OWN"]) == "V", r["OWN"]["a"], ver(s, i, x["REL"]) == "V", x["REL"]["a"]]): cl[s, C[s][i]][j] += y
            t = [sum(c[j] for c in cl.values()) for j in range(6)]; ci = boot(cl, {"d": lambda t: t[4] - t[0], "w": lambda t: t[5] / t[3], "wn": lambda t: t[5] / t[1]})
            Ct[f] = {"tasks with a related item": has, "solved none / all / related only": [t[0], t[2], t[4]], "solved related only - none": t[4] - t[0], "CI": CI(ci["d"]), "work related only / all": R4(t[5] / t[3]), "CI work vs all": CI(ci["w"]),
                     "work none / all": R4(t[1] / t[3]), "work related only / none": R4(t[5] / t[1]), "CI work vs none": CI(ci["wn"])}
        K4 = {f"{20 * f:g}s": Ct[f]["CI"][0] > 0 and Ct[f]["work related only / all"] <= 0.90 for f in JUDGED}
    out["C (diagnosis: ideal choice)"] = {f"{20 * f:g}s": v for f, v in Ct.items()}

    fail = max((a / max(1, b) for k, v in out.items() if k.startswith("offers without") for a, b in [v]), default=0)
    unk = sum(x.get("unknown", 0) for x in data.values()); runs = sum(len(x["rows"]) * 6 for x in data.values())
    out["validity"] = {"share of offers without three shadows": R4(fail), "unknown share": R4(unk / max(1, runs)), "valid": fail <= 0.20 and unk <= 0.01 * runs}
    out["criteria"] = {"K1": K1, "K1n (without the defining identity)": K1n, "K2": K2, "K3a (content: own vs shadow)": K3a, "K3b (net benefit: own vs none)": K3b, "K4 (diagnosis)": K4}
    al = lambda c: None if None in c.values() else all(c.values())
    m = {k: al(v) for k, v in out["criteria"].items()}; out["met"] = m
    if not out["validity"]["valid"]: v = "undecided (validity)"
    elif not m["K1"]: v = "no: hold activation, analyse"
    else:
        v = "yes, for directly related tasks" + (" beyond the defining identity" if m["K1n (without the defining identity)"] else ", only as reuse through the defining identity") + ("; also for unrelated tasks" if m["K2"] else "; not shown for unrelated tasks")
        if m["K4 (diagnosis)"] is not None: v += "; activation research may be proposed" if m["K4 (diagnosis)"] else "; hold activation, analyse"
    out["verdict: does acquired knowledge have causal value"] = v
    out["verdict: does the engine turn it into net benefit"] = None if m["K3a (content: own vs shadow)"] is None or m["K3b (net benefit: own vs none)"] is None else bool(m["K3a (content: own vs shadow)"] and m["K3b (net benefit: own vs none)"])
    json.dump(out, open(os.path.join(d, f"judgment_{cfg}{'_' + check if check else ''}.json"), "w"), indent=1, ensure_ascii=False)
    return out


def show(o):
    for k, v in o.items():
        if isinstance(v, dict) and k in ("A", "B", "C (diagnosis: ideal choice)"):
            for a, b in v.items(): print(k[0], a, json.dumps(b, ensure_ascii=False))
        else: print(k, json.dumps(v, ensure_ascii=False))


if __name__ == "__main__":
    show(main(*sys.argv[1:5]))
