"""L3-SR6: invariant concepts (constants) invented from the substrate, with self-generated boundary points
(contract results/L3/L3_SR6_CONTRACT.md, 0dca3f35). The SR5 frozen engine (l3s5_axiom) is used unchanged; this file
adds only
  E1  boundary points: fixed points of the substrate's own unary operators, reached by iterating each operator from
      the observed inputs, plus one operator step from each fixed point; labelled by queries and added to the
      observations every law must reproduce (points where the reference itself is undefined are left out);
  E2  E1 + invariant concepts: terms over x (size <= 6) that are total and take one value on every observed and
      boundary point; each becomes a concept r = c(x), tried one at a time in y = t(x, r) (size <= 3) and in the
      guarded law over (x, r), for families that the SR5 stages left unsolved;
  E4  E1 + the same stage with human-given primitive constants (nat 0..9, list ()) as control.
Usage: python3 l3s6_axiom.py ARM dom out.json"""
import json, sys, time
import loop2, loop3, loop3_suite as S, l3_learn as L, splits
import l3s5_axiom as X

MAN = json.load(open("results/L3/FAMILY_MANIFEST.json"))
DEV = [tuple(p) for p in MAN["dev"]]
K_SIZE, K_CAP, K_MAX = 6, 150000, 40
HUMAN = {"nat": list(range(10)), "list": [()], "rel": []}


# ---------------------------------------------------------------- boundary points from substrate dynamics
FIXMEMO = None       # SR16: {(op, x): fixed point reached from x or None}, shared by every task of a session


def _fix_of(name, h, x, steps):
    u = x
    for _ in range(steps):
        try:
            w = h(u)
        except Exception:
            w = None
        if w is None or loop2.DOM["big"](w):
            return None
        if w == u:
            return (u,)
        u = w
    return None


def boundary_points(xs, cap=64, steps=200):
    fix = []
    for name, h in loop2.UNARY.items():
        for x in xs:
            if FIXMEMO is None:
                r = _fix_of(name, h, x, steps)
            else:
                k = (name, x, steps)
                if k not in FIXMEMO:
                    FIXMEMO[k] = _fix_of(name, h, x, steps)
                r = FIXMEMO[k]
            if r is not None and r[0] not in fix:
                fix.append(r[0])
    pts = list(fix)
    for w in fix:
        for h in loop2.UNARY.values():
            try:
                v = h(w)
            except Exception:
                v = None
            if v is not None and not loop2.DOM["big"](v) and v not in pts:
                pts.append(v)
    pts.sort(key=lambda p: (len(repr(p)), repr(p)))
    return pts[:cap], fix


class ObsB(X.Obs):
    def __init__(self, dom, fam, seed, boundary=True):
        super().__init__(dom, fam, seed)
        self.boundary, self.excluded = [], []
        if boundary:
            pts, _ = boundary_points([x for x, _ in self.all])
            have = {x for x, _ in self.all}
            for b in pts:
                if b in have:
                    continue
                y = self.y(b)
                if y is None:
                    self.excluded.append(b)      # outside the target's own domain
                    continue
                self.boundary.append(b); self.all.append((b, y))


# ---------------------------------------------------------------- invariant concepts
def invent_constants(P, n_boundary, nq=12, max_size=None):
    """P: points (observed first, the last n_boundary are boundary points). Returns (constants, conditional):
    constants = [(term, value, size)] total and single-valued on P (smallest term per value, size order);
    conditional = terms single-valued on the observed points but undefined / different at a boundary point.
    Enumeration is de-duplicated on a probe Q (nq observed + nq boundary points, memory bound); every candidate is
    then checked on all of P."""
    nb = len(P) - n_boundary
    Q = P[:nq] + P[nb:nb + nq]
    qb = min(nq, nb)
    consts, cond, seen_val = [], [], set()
    ks = K_SIZE if max_size is None else min(K_SIZE, max_size)
    if ks < 0:
        return [], []
    for t, s, v in X.enum_terms([("x", tuple(Q))], lambda t, i: X.ev_x(t, Q[i]), ks, cap=K_CAP):
        if v[0] is None or any(a != v[0] for a in v[:qb]):
            continue
        full = [X.ev_x(t, p) for p in P]
        obs_part = full[:nb]
        if obs_part[0] is None or any(a != obs_part[0] for a in obs_part):
            continue
        if all(a == obs_part[0] for a in full):
            if obs_part[0] not in seen_val and len(consts) < K_MAX:
                seen_val.add(obs_part[0]); consts.append((t, obs_part[0], s))
        elif len(cond) < 40:
            bad = [P[nb + i] for i, a in enumerate(full[nb:]) if a != obs_part[0]]
            cond.append({"term": repr(t), "size": s, "value_on_observed": obs_part[0], "fails_at": repr(bad[:3])})
    return consts, cond


def sub(t, c):
    if t == "u":
        return "x"
    if t == "r":
        return c
    return (t[0],) + tuple(sub(a, c) for a in t[1:])


def predictor(spec):
    f = spec["form"]
    if f in ("K2", "K4"):
        if spec.get("c") is not None and spec.get("c_exec") != "value":   # invented: the concept is its definition
            ct = X._lit(spec["c"])
            cf = lambda x: X.ev_x(ct, x)
        else:                                               # human primitive constant
            cv = spec["c_value"]
            cf = lambda x: cv
        if f == "K2":
            t = X._lit(spec["t"])
            return lambda x: (lambda r: None if r is None else X.ev_xr(t, x, r))(cf(x))
        a, b, p, q = (X._lit(spec[k]) for k in ("a", "b", "p", "q"))
        def g(x):
            r = cf(x)
            if r is None:
                return None
            pv, qv = X.ev_xr(p, x, r), X.ev_xr(q, x, r)
            if pv is None or qv is None:
                return None
            return X.ev_xr(a if pv == qv else b, x, r)
        return g
    return X.predictor(spec)


def holds(spec, obs):
    return X.holds(predictor(spec), obs)


def _excluded(spec):
    """AR2 objective hook (l3s7_axiom.EXCLUDE; module looked up, no import: l3s7 imports this module)"""
    m = sys.modules.get("l3s7_axiom")
    return bool(m and m.excluded(spec))


CONST_SEMANTIC = False   # AR7 P0-2: restore an invented constant as the total executable law of its value
KCACHE = None   # AR6: {(constant, fit inputs, fit labels): (K2 specs, K4 specs)}; the enumerations read obs.fit only


def _k_specs(xs, ys, t_c, val, size, human, k2max=3, k4=True):
    cvec = tuple(val for _ in xs)
    base = {"c": None if human else repr(t_c), "c_value": val, "c_size": size}
    if CONST_SEMANTIC and not human:            # AR7: the invented constant is executed as its value (its meaning on every
        base["c_exec"] = "value"                # observed input); the defining term stays its description
    leaves = [("u", tuple(xs)), ("r", cvec)]
    ev = lambda t, i: X.ev_xr(t, xs[i], cvec[i])
    if k2max >= 0:
        for t, s, v in X.matches(leaves, ev, k2max, ys, cap=60000):
            yield {"form": "K2", "t": X._r(t), "size": s} | base
    if not k4:
        return
    for k, (a, b, p, q) in enumerate(X.guarded(leaves, ev, list(ys))):
        if k > 300:
            break
        yield {"form": "K4", "a": X._r(a), "b": X._r(b), "p": X._r(p), "q": X._r(q)} | base


def _cached(st):
    """read a shared lazy sequence: the items produced so far, then continue the same generator"""
    i = 0
    while True:
        if i < len(st["list"]):
            yield st["list"][i]; i += 1; continue
        if st["gen"] is None:
            return
        nxt = next(st["gen"], None)
        if nxt is None:
            st["gen"] = None
            return
        st["list"].append(nxt)


K_BOUND = None   # AR8 D (D8G): only K laws shorter than this (the explanation in hand); None = no bound


def k_lower_bound():
    """shortest possible K law: a one-node term over r and a one-node constant description"""
    S7 = sys.modules["l3s7_axiom"]
    return S7.TAG + 2 * S7.tbits("x")


K_SCREEN = False   # AR9 A-H1: absence of a K law for a constant is proven on 3 fit points first (minimal refuting evidence)
KSTATS = [0, 0, 0]  # constants screened, refuted on the 3 points, screens without a conclusion (cap hit)


def _k_possible(xs, ys, val, k2max, k4):
    """False only if no K2 (size <= k2max) and no K4 law with constant val exists on 3 of the fit points: then none exists
    on all of them (observational-equivalence enumeration is complete on the subset and prunes less there)."""
    KSTATS[0] += 1
    idx = sorted(set(int(i * len(xs) / 3) for i in range(3)))
    xq = [xs[i] for i in idx]; yq = [ys[i] for i in idx]
    cv = tuple(val for _ in xq)
    leaves = [("u", tuple(xq)), ("r", cv)]
    ev = lambda t, i: X.ev_xr(t, xq[i], cv[i])
    c0 = X.CAP_HITS[0]
    k = 3 if k4 else k2max                      # a K4 branch term alone may explain all 3 points
    if k >= 0 and next(X.matches(leaves, ev, k, yq, cap=60000), None) is not None:
        return True
    if k4 and next(X.guarded(leaves, ev, yq), None) is not None:
        return True
    if X.CAP_HITS[0] != c0:
        KSTATS[2] += 1
        return True
    KSTATS[1] += 1
    return False


def fit_K(obs, consts, human):
    xs = [x for x, _ in obs.fit]; ys = tuple(y for _, y in obs.fit)
    if K_BOUND is not None:                 # AR8 D: constants and terms in cost order, only below the bound
        S7 = sys.modules["l3s7_axiom"]
        for t_c, val, size in consts:
            nb = S7.tbits("x")
            room = K_BOUND - S7.TAG - (S7.vbits(val) if human else S7.tbits(t_c))   # bits left for the law's terms
            if room <= nb:
                continue
            k2max = min(3, int(room / nb - 1e-9) - 1)   # a term of size s has at least s + 1 nodes
            if K_SCREEN and len(xs) > 3 and not _k_possible(xs, ys, val, k2max, room > 4 * nb):
                continue
            specs = _k_specs(xs, ys, t_c, val, size, human, k2max=k2max, k4=room > 4 * nb)
            for spec in specs:
                if S7.LT(spec) < K_BOUND and holds(spec, obs) and not _excluded(spec):
                    return spec
        return None
    for t_c, val, size in consts:
        if K_SCREEN and len(xs) > 3 and not _k_possible(xs, ys, val, 3, True):
            continue
        if KCACHE is None:
            specs = _k_specs(xs, ys, t_c, val, size, human)
        else:                                       # same fit inputs and labels -> the same candidate sequence
            key = (repr(t_c), repr(val), size, human, repr(xs), repr(ys))
            if key not in KCACHE:
                KCACHE[key] = {"list": [], "gen": _k_specs(xs, ys, t_c, val, size, human)}
            specs = _cached(KCACHE[key])
        for spec in specs:
            if holds(spec, obs) and not _excluded(spec):
                return spec
    return None


def run(arm, dom, out):
    run_pairs(arm, dom, out, DEV, MAN["dev_hash"], allow_eval=False)


def run_pairs(arm, dom, out, pairs, expected_hash, allow_eval):
    """the engine on a family list fixed by a contract; refuses to start on a list / hash mismatch (splits.guard)"""
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (2 * 2 ** 30, 2 * 2 ** 30))
    splits.guard(pairs, expected_hash, allow_eval=allow_eval)
    loop3.set_dom(dom)
    fams = [f for d, f in pairs if d == dom]
    res, inv_log = {}, {}
    for seed in X.SEEDS:
        solved = {}
        consts, cond = None, None
        for fam in fams:
            t0 = time.process_time()
            obs = ObsB(dom, fam, seed)
            spec, status = None, None
            try:
                spec = X.fit_L2(obs)
                if spec is None and dom == "rel":
                    spec = X.fit_L1(obs)
                for f in (X.fit_L3, X.fit_L4x, X.fit_L4r):
                    if spec is None:
                        spec = f(obs)
            except MemoryError:
                spec, status = None, "UNKNOWN (memory 2 GiB)"
            res[f"{fam}|{seed}"] = {"spec": spec, "queries": obs.queries, "cpu": round(time.process_time() - t0, 2),
                                   "n_obs": len(obs.all), "n_boundary": len(obs.boundary),
                                   "boundary": [repr(b) for b in obs.boundary][:12],
                                   "boundary_excluded": len(obs.excluded), "status": status}
            if spec is not None:
                solved[fam] = spec
            print(seed, fam.ljust(26), spec["form"] if spec else None, res[f"{fam}|{seed}"]["cpu"], flush=True)
        c1(dom, fams, seed, solved, res)
        if dom == "rel":
            c2(dom, fams, seed, solved, res)
        if arm in ("E2", "E4"):
            t0 = time.process_time()
            if arm == "E2":
                o0 = ObsB(dom, fams[0], seed)
                P = [x for x, _ in o0.all]
                consts, cond = invent_constants(P, len(o0.boundary))
            else:
                consts, cond = [(None, v, 0) for v in HUMAN[dom]], []
            inv_cpu = round(time.process_time() - t0, 2)
            inv_log[seed] = {"constants": [[repr(t), v, s] for t, v, s in consts], "conditional": cond,
                             "cpu": inv_cpu, "from_family": fams[0]}
            print(seed, "constants", [(v, s) for _, v, s in consts], "conditional", len(cond), inv_cpu, flush=True)
            for fam in fams:
                if fam in solved:
                    continue
                t0 = time.process_time()
                obs = ObsB(dom, fam, seed)
                try:
                    spec = fit_K(obs, consts, human=(arm == "E4"))
                except MemoryError:
                    spec = None
                r = res[f"{fam}|{seed}"]
                r["cpu"] = round(r["cpu"] + time.process_time() - t0, 2); r["queries"] += obs.queries
                if spec is not None:
                    solved[fam] = spec; r["spec"] = spec; r["status"] = None
                print(seed, fam.ljust(26), "K", spec and (spec["form"], spec.get("c"), spec["c_value"]), flush=True)
            c1(dom, fams, seed, solved, res)
    json.dump({"arm": arm, "dom": dom, "results": res, "invention": inv_log}, open(out, "w"), indent=1, default=str)


def c1(dom, fams, seed, solved, res):
    changed = True
    while changed:
        changed = False
        for fam in fams:
            if fam in solved:
                continue
            t0 = time.process_time()
            obs = ObsB(dom, fam, seed)
            try:
                spec = X.fit_concept(obs, [(f2, s2) for f2, s2 in solved.items() if s2["form"] not in ("K2", "K4")])
            except MemoryError:
                spec = None
            r = res[f"{fam}|{seed}"]
            r["cpu"] = round(r["cpu"] + time.process_time() - t0, 2); r["queries"] += obs.queries
            if spec is not None:
                solved[fam] = spec; r["spec"] = spec; r["status"] = None; changed = True
                print(seed, fam.ljust(26), "C1 via", spec["concept_family"], flush=True)


def c2(dom, fams, seed, solved, res):
    for fam in fams:
        if fam in solved:
            continue
        t0 = time.process_time()
        obs = ObsB(dom, fam, seed)
        try:
            inv = X.invent_concepts(obs)
            spec = X.fit_concept(obs, inv, invented_laws=True)
        except MemoryError:
            inv, spec = [], None
        r = res[f"{fam}|{seed}"]
        r["cpu"] = round(r["cpu"] + time.process_time() - t0, 2); r["queries"] += obs.queries
        r["n_invented_concepts"] = len(inv)
        if spec is not None:
            solved[fam] = spec; r["spec"] = spec; r["status"] = None
        print(seed, fam.ljust(26), "C2", spec and spec["laws"], spec and spec["t"], flush=True)


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2], sys.argv[3])
