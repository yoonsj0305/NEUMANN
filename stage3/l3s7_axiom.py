"""L3-SR7 (contract results/L3/L3_SR7_CONTRACT.md, 02d25312): MDL axiom selection with a compression condition, and
progress-based recursion + partial invariance + recursive concept invention (generalised C2), on top of the frozen
SR6 engine (l3s5_axiom / l3s6_axiom are imported, not changed).
Arms: B = MDL; C = progress + invariance + R stage; D = B + C. (A = recorded SR6 E2.)
Usage: python3 l3s7_axiom.py ARM dom out.json"""
import json, math, sys, time
import loop2, loop3, splits
import l3s5_axiom as X, l3s6_axiom as Z

SCOPE_PTS = None   # AR3 c (C-S): unlabelled verification points added to the equivalence key of label-free term families
EXCL_HITS = [0]    # AR3: specs tested against an objective condition (a level with a test is condition-dependent)
EXCLUDE = None     # AR2: objective condition at every acceptance point (None = discovery). A spec it rejects is skipped.


def excluded(spec):
    if EXCLUDE is None:
        return False
    EXCL_HITS[0] += 1
    try:
        return bool(EXCLUDE(spec))
    except Exception:
        return True

MAN = json.load(open("results/L3/FAMILY_MANIFEST.json"))
PAIRS = [tuple(p) for p in MAN["dev"]] + [tuple(p) for p in MAN["eval_sealed"]]
HASH = "378052d22b1596a5"
R_BETA, R_SIGMA, R_T, R_MAX, R_DEPTH = 1, 2, 3, 300, 400


# ---------------------------------------------------------------- encoding (bits)
def gamma(n):                       # Elias gamma of n >= 1
    return 2 * int(math.log2(n)) + 1


def vbits(v):
    if isinstance(v, int):
        return gamma(v + 1)
    if isinstance(v, tuple) and len(v) == 2 and isinstance(v[0], int) and isinstance(v[1], int) and loop2.DOM["name"] == "rel":
        return gamma(v[0]) + v[0] * v[0]
    if isinstance(v, (tuple, list)):
        return gamma(len(v) + 1) + 2 * len(v)
    return 64


def nodes(t):
    if isinstance(t, str):
        return 1
    return 1 + sum(nodes(a) for a in t[1:])


def tbits(t):
    t = X._lit(t) if isinstance(t, str) else t
    return nodes(t) * math.log2(len(loop2.UNARY) + len(loop2.BINARY) + 3)


TAG = 3.0


def LT(spec, n_solved=1):
    f = spec["form"]
    hb = math.log2(len(loop2.UNARY))
    if f in ("L2",):
        return TAG + tbits(spec["t"])
    if f == "L4x":
        return TAG + sum(tbits(spec[k]) for k in "abpq")
    if f in ("L3", "L4r"):
        body = tbits(spec["t"]) if f == "L3" else sum(tbits(spec[k]) for k in "abpq")
        base = sum(vbits(X._lit(k)) + vbits(_tup(v)) for k, v in spec["base"])
        return TAG + hb + body + base
    if f == "L1":
        return TAG + 1 + sum(tbits(a) for a in spec["axioms"])
    if f == "C1":
        return TAG + math.log2(max(2, n_solved)) + tbits(spec["t"])
    if f == "C2":
        return TAG + sum(tbits(l) for l in spec["laws"]) + tbits(spec["t"])
    if f == "LC":                        # AR10 C: a term over the base operations and acquired laws used as operations
        return TAG + nodes(X._lit(spec["t"])) * math.log2(len(loop2.UNARY) + len(loop2.BINARY) + 3 + max(2, n_solved))
    if f == "K2":
        return TAG + tbits(spec["t"]) + (tbits(spec["c"]) if spec.get("c") else vbits(spec["c_value"]))
    if f == "K4":
        return TAG + sum(tbits(spec[k]) for k in "abpq") + (tbits(spec["c"]) if spec.get("c") else vbits(spec["c_value"]))
    if f == "R":
        return TAG + hb + tbits(spec["beta"]) + tbits(spec["sigma"]) + tbits(spec["t"])
    if f == "M54":                       # AR54: the term (laws are referenced, not re-described)
        return TAG + tbits(spec["t"]) + len(spec["laws"]) * math.log2(max(2, n_solved) + 1)
    if f == "SELF":                      # AR49: transforms + relation + base table
        return TAG + sum(tbits(t) for t in spec["s"]) + tbits(spec["h"]) + sum(vbits(_tup(k)) + vbits(_tup(v)) for k, v in spec["base"])
    if f == "REC":                       # AR47: measure + relation + base value
        return TAG + tbits(spec["g"]) + tbits(spec["h"]) + vbits(spec["c"])
    raise ValueError(f)


def _tup(v):
    return tuple(_tup(a) for a in v) if isinstance(v, list) else v


def LD(obs):
    return sum(vbits(y) for _, y in obs.all)


# ---------------------------------------------------------------- dynamics: progress and invariance
def dynamics(xs):
    out = {}
    for name, h in loop2.UNARY.items():
        idem, moved = True, False
        for u in xs:
            try:
                w = h(u)
                ww = h(w) if w is not None else None
            except Exception:
                continue
            if w is None or ww is None:
                continue
            if w != u:
                moved = True
            if ww != w:
                idem = False
        conv = X.converging(h, xs)
        out[name] = "progressive" if conv and moved and not idem else ("normalizer" if idem and moved else "other")
    return out


def invariances(obs):
    """target invariances G_y: ops g with y(g u) == y(u) on the fit inputs (g u labelled by queries), g not identity"""
    G = []
    for name, g in loop2.UNARY.items():
        ok, moved = True, False
        for x, y in obs.fit:
            try:
                w = g(x)
            except Exception:
                w = None
            if w is None or loop2.DOM["big"](w):
                continue
            if w != x:
                moved = True
            if obs.y(w) != y:
                ok = False; break
        if ok and moved:
            G.append(name)
    return G


# ---------------------------------------------------------------- candidate fitters (per h)
def fit_L3_h(obs, hs):
    out = []
    xs = [x for x, _ in obs.fit]
    for hname in hs:
        h = loop2.UNARY[hname]
        if not X.converging(h, [x for x, _ in obs.all]) or all(h(x) == x for x in xs):
            continue
        pts, _ = X.chain_points(h, xs)
        if not pts:
            continue
        ys = tuple(obs.y(u) for u in pts); rs = [obs.y(h(u)) for u in pts]
        if any(v is None for v in ys) or any(v is None for v in rs):
            continue
        leaves = [("u", tuple(pts)), ("r", tuple(rs))]
        for t, s, v in X.enum_terms(leaves, lambda t, i: X.ev_xr(t, pts[i], rs[i]), 4):
            if v == ys and t not in ("u",):
                spec = {"form": "L3", "h": hname, "t": X._r(t), "size": s,
                        "base": [[repr(b), obs.y(b)] for b in sorted(X._all_bases(h, obs), key=repr)]}
                if X.holds(X.predictor(spec), obs):
                    out.append(spec); break
    return out


def fit_L4r_h(obs, hs):
    out = []
    xs = [x for x, _ in obs.fit]
    for hname in hs:
        h = loop2.UNARY[hname]
        if not X.converging(h, [x for x, _ in obs.all]) or all(h(x) == x for x in xs):
            continue
        pts, _ = X.chain_points(h, xs)
        if not pts:
            continue
        ys = [obs.y(u) for u in pts]; rs = [obs.y(h(u)) for u in pts]
        if any(v is None for v in ys + rs):
            continue
        leaves = [("u", tuple(pts)), ("r", tuple(rs))]
        for k, (a, b, p, q) in enumerate(X.guarded(leaves, lambda t, i: X.ev_xr(t, pts[i], rs[i]), ys)):
            if k > 300:
                break
            spec = {"form": "L4r", "h": hname, "a": X._r(a), "b": X._r(b), "p": X._r(p), "q": X._r(q),
                    "base": [[repr(bb), obs.y(bb)] for bb in sorted(X._all_bases(h, obs), key=repr)]}
            if X.holds(X.predictor(spec), obs):
                out.append(spec); break
    return out


# ---------------------------------------------------------------- R: recursive concepts (generalised C2)
def z_fn(h, beta, sigma):
    def z(x, depth=0):
        if depth > R_DEPTH:
            return None
        try:
            w = h(x)
        except Exception:
            return None
        if w is None:
            return None
        if w == x:
            return X.ev_x(beta, x)
        r = z(w, depth + 1)
        return None if r is None else X.ev_xr(sigma, x, r)
    return z


def syntactic_terms(leaves, k):
    by = {0: list(leaves)}
    for s in range(1, k + 1):
        cur = [(op, p) for op in loop2.UNARY for p in by[s - 1]]
        cur += [(op, p, q) for op in loop2.BINARY for s1 in range(s) for p in by[s1] for q in by[s - 1 - s1]]
        by[s] = cur
    return [(t, s) for s in range(k + 1) for t in by[s]]


def contains_r(t):
    return t == "r" or (isinstance(t, tuple) and any(contains_r(a) for a in t[1:]))


def recursive_concepts(obs, progressive, G):
    xs = [x for x, _ in obs.fit]
    probe = xs[:8]
    betas = [t for t, _ in syntactic_terms(["x"], R_BETA)]
    sigmas = [t for t, _ in syntactic_terms(["u", "r"], R_SIGMA) if contains_r(t)]
    gs = [loop2.UNARY[g] for g in G]
    seen, out = set(), []
    for hname in progressive:
        h = loop2.UNARY[hname]
        for beta in betas:
            for sigma in sigmas:
                z = z_fn(h, beta, sigma)
                pv = tuple(z(u) for u in probe)
                if any(v is None for v in pv) or len(set(pv)) == 1 or pv == tuple(probe) or ("p", pv) in seen:
                    continue
                if any(z(g(u)) != z(u) for g in gs for u in probe if g(u) is not None):
                    continue
                fv = tuple(z(u) for u in xs)
                if any(v is None for v in fv) or fv in seen or fv == tuple(xs):
                    continue
                seen.add(("p", pv)); seen.add(fv)
                out.append((hname, beta, sigma, fv))
                if len(out) >= R_MAX:
                    return out
    return out


def fit_R(obs, progressive, G, accept):
    xs = [x for x, _ in obs.fit]; ys = tuple(y for _, y in obs.fit)
    cands = recursive_concepts(obs, progressive, G)
    for hname, beta, sigma, zs in cands:
        leaves = [("u", tuple(xs)), ("r", zs)]
        for t, s, v in X.enum_terms(leaves, lambda t, i: X.ev_xr(t, xs[i], zs[i]), R_T, cap=20000):
            if v == ys:
                spec = {"form": "R", "h": hname, "beta": X._r(beta), "sigma": X._r(sigma), "t": X._r(t), "size": s}
                if X.holds(predictor(spec), obs) and accept(spec):
                    return spec, len(cands)
                break
    return None, len(cands)


def _norm(spec):
    """JSON turns tuple values into lists; base facts are restored to the domain's tuple values (evaluation path only,
    change 1 of the SR7 contract: BUGS.md 2026-12-11)"""
    if isinstance(spec, dict):
        out = {k: _norm(v) for k, v in spec.items()}
        if "base" in out:
            out["base"] = [[k, _tup(v)] for k, v in out["base"]]
        return out
    if isinstance(spec, list):
        return [_norm(a) for a in spec]
    return spec


def lc_op(p):
    """AR10 C: an acquired law as a unary operation (undefined input or result -> the term is undefined); the same
    wrapper is used by the enumeration (injected into loop2.UNARY) and by the law's predictor"""
    def g(a):
        if a is None:
            raise ValueError("undefined")
        v = p(a)
        if v is None:
            raise ValueError("undefined")
        return v
    return g


def lc_eval(t, x, fns):
    U, B = loop2.UNARY, loop2.BINARY

    def rec(t):
        if t == "x":
            return x
        if len(t) == 2:
            return (fns.get(t[0]) or U[t[0]])(rec(t[1]))
        return B[t[0]](rec(t[1]), rec(t[2]))
    try:
        v = rec(t)
    except Exception:
        return None
    return None if v is None or loop2.DOM["big"](v) else v


def predictor(spec):
    spec = _norm(spec)
    if spec.get("form") == "FACT":                           # AR24: enumeration-free fact decomposition (l3facts)
        import l3facts
        return l3facts.from_spec(spec)
    if spec.get("form") == "M54":                            # AR54: a relation over quantities (l3m54)
        laws = [predictor(_norm(L)) for L in spec["laws"]]
        t = X._lit(spec["t"])
        import l3m54
        return lambda x: l3m54.ev(t, dict({"x": x}, **{f"z{i}": (lambda v: v)(f(x)) for i, f in enumerate(laws)}), laws)
    if spec.get("form") == "SELF":                           # AR49: a self-reference acquired by the substrate
        import l3substrate
        return l3substrate.predictor(spec)
    if spec.get("form") == "REC":                            # AR47: an invented self-relation (l3invent)
        if spec.get("dom") == "list":                        # AR48: the same form in the list domain (l3transfer)
            import l3transfer
            return l3transfer.predictor(spec)
        import l3invent
        return l3invent.predictor(spec)
    if spec.get("form") in ("STRUCT", "STRUCTURE"):         # AR21: structural constructions (l3struct)
        import l3struct
        return l3struct.predictor(spec)
    if spec["form"] == "LC":
        fns = {k: lc_op(predictor(v)) for k, v in spec["ops"].items()}
        t = X._lit(spec["t"])
        return lambda x: lc_eval(t, x, fns)
    if spec["form"] == "R":
        z = z_fn(loop2.UNARY[spec["h"]], X._lit(spec["beta"]), X._lit(spec["sigma"]))
        t = X._lit(spec["t"])
        return lambda x: (lambda r: None if r is None else X.ev_xr(t, x, r))(z(x))
    if spec["form"] == "C1":                 # AR3 a: the concept may be any form (K2/K4/R raised in X.predictor)
        z, t = predictor(spec["concept"]), X._lit(spec["t"])
        return lambda x: (lambda zv: None if zv is None else X.ev_xr(t, x, zv))(z(x))
    return Z.predictor(spec)


# ---------------------------------------------------------------- driver
def run(arm, dom, out):
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (2 * 2 ** 30, 2 * 2 ** 30))
    splits.guard(PAIRS, HASH, allow_eval=True)
    loop3.set_dom(dom)
    fams = [f for d, f in PAIRS if d == dom]
    mdl, prog = arm in ("B", "D"), arm in ("C", "D")
    res, inv_log = {}, {}
    for seed in X.SEEDS:
        solved = {}
        obs_cache = {}

        def O(fam):
            if fam not in obs_cache:
                obs_cache[fam] = Z.ObsB(dom, fam, seed)
            return obs_cache[fam]

        def accept_fn(obs):
            ld = LD(obs)
            return (lambda spec: (not mdl) or LT(spec, len(solved)) < ld)

        for fam in fams:
            t0 = time.process_time()
            obs = O(fam); q0 = obs.queries
            rec = {"L_D": round(LD(obs), 1), "status": None}
            dyn = dynamics([x for x, _ in obs.all])
            hs = [h for h in loop2.UNARY if (dyn[h] == "progressive" if prog else True)]
            rec["dynamics"] = dyn
            if prog:
                rec["invariances"] = invariances(obs)
            spec = None
            try:
                if mdl:
                    cands = [c for c in [X.fit_L2(obs), X.fit_L1(obs) if dom == "rel" else None] if c]
                    cands += fit_L3_h(obs, hs)
                    c4 = X.fit_L4x(obs)
                    cands += [c4] if c4 else []
                    cands += fit_L4r_h(obs, hs)
                    scored = sorted(((LT(c), i, c) for i, c in enumerate(cands)), key=lambda z: (z[0], z[1]))
                    rec["candidates"] = [{"form": c["form"], "h": c.get("h"), "L_T": round(l, 1)} for l, _, c in scored]
                    spec = next((c for l, _, c in scored if l < rec["L_D"]), None)
                else:
                    spec = X.fit_L2(obs)
                    if spec is None and dom == "rel":
                        spec = X.fit_L1(obs)
                    if spec is None:
                        r3 = fit_L3_h(obs, hs) if prog else [X.fit_L3(obs)]
                        spec = next((c for c in r3 if c), None)
                    if spec is None:
                        spec = X.fit_L4x(obs)
                    if spec is None:
                        r4 = fit_L4r_h(obs, hs) if prog else [X.fit_L4r(obs)]
                        spec = next((c for c in r4 if c), None)
            except MemoryError:
                spec, rec["status"] = None, "UNKNOWN (memory 2 GiB)"
            rec.update(spec=spec, L_T=round(LT(spec), 1) if spec else None, stage="1",
                       queries=obs.queries - q0, cpu=round(time.process_time() - t0, 2))
            res[f"{fam}|{seed}"] = rec
            if spec is not None:
                solved[fam] = spec
            print(seed, fam.ljust(26), spec and spec["form"], spec and spec.get("h"), rec["L_T"], rec["L_D"], rec["cpu"], flush=True)
        later_stages(arm, dom, fams, seed, solved, res, O, accept_fn, prog, inv_log)
    json.dump({"arm": arm, "dom": dom, "results": res, "invention": inv_log}, open(out, "w"), indent=1, default=str)


def later_stages(arm, dom, fams, seed, solved, res, O, accept_fn, prog, inv_log):
    def stage(name, fn):
        for fam in fams:
            if fam in solved:
                continue
            r = res[f"{fam}|{seed}"]
            t0 = time.process_time(); obs = O(fam); q0 = obs.queries
            try:
                spec = fn(fam, obs)
            except MemoryError:
                spec = None
            r["cpu"] = round(r["cpu"] + time.process_time() - t0, 2); r["queries"] += obs.queries - q0
            if spec is not None and accept_fn(obs)(spec):
                solved[fam] = spec; r.update(spec=spec, L_T=round(LT(spec, len(solved)), 1), stage=name, status=None)
                print(seed, fam.ljust(26), name, spec["form"], r["L_T"], flush=True)

    def c1(fam, obs):
        return X.fit_concept(obs, [(f2, s2) for f2, s2 in solved.items() if s2["form"] in ("L1", "L2", "L3", "L4x", "L4r", "C1", "C2")])

    def c1_fix():
        n = -1
        while n != len(solved):
            n = len(solved); stage("C1", c1)

    c1_fix()
    if dom == "rel":
        stage("C2", lambda fam, obs: X.fit_concept(obs, X.invent_concepts(obs), invented_laws=True))
    o0 = O(fams[0])
    consts, cond = Z.invent_constants([x for x, _ in o0.all], len(o0.boundary))
    inv_log[seed] = {"constants": [[repr(t), v, s] for t, v, s in consts]}
    stage("K", lambda fam, obs: Z.fit_K(obs, consts, human=False))
    if prog:
        def rstage(fam, obs):
            r = res[f"{fam}|{seed}"]
            progressive = [h for h, k in r["dynamics"].items() if k == "progressive"]
            spec, n = fit_R(obs, progressive, r.get("invariances", []), accept_fn(obs))
            r["n_recursive_concepts"] = n
            return spec
        stage("R", rstage)
    c1_fix()


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2], sys.argv[3])
