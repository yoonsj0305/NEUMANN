"""L3-SR8 (contract results/L3/L3_SR8_CONTRACT.md, cbda52b6): goal-directed axiomatization, step 1. Same law
language, encoding, compression condition and verifier as SR7 D; the discovery computation changes:
  Q  counterexample-selected points: terms are distinguished only on a small point set grown by counterexamples
  M  MDL as search order: hypothesis families are visited by a lower bound of L(T) computed from the observations;
     families whose bound cannot beat the best (or L(D)) are not searched
  R stage, target invariances and "collect every candidate" are deleted.
Arms: E (Q + M), EnoQ (all points), EnoM (collect all, then select).  Usage: python3 l3s8_axiom.py ARM dom out.json"""
import json, sys, time
import loop2, loop3, splits
import l3s5_axiom as X, l3s6_axiom as Z, l3s7_axiom as S7

NQ, MAXIT, NGUARD = 12, 64, 300
CUT = [0]          # AR3: CEGIS / guard enumerations cut by MAXIT or NGUARD (completeness flag for reuse)


def first_fail(spec, obs):
    pred = S7.predictor(spec)
    for x, y in obs.all:
        try:
            if pred(x) != y:
                return x
        except Exception:
            return x
    return None


def cegis(init, solve_on, obs, expand, stats):
    """search on point set Q; a candidate that matches Q is checked on all observations; its counterexample grows Q"""
    Q = list(init)
    for it in range(MAXIT):
        grown = False
        for spec in solve_on(Q):
            cx = first_fail(spec, obs)
            if cx is None:
                if S7.excluded(spec):                       # AR2: fits the observations but not the objective
                    continue
                stats["iters"] = stats.get("iters", 0) + it; stats["Q"] = max(stats.get("Q", 0), len(Q))
                return spec
            new = [p for p in expand(cx) if p not in Q]
            if new:
                Q += new; grown = True; break
        if not grown:
            break
    else:
        CUT[0] += 1
    stats["iters"] = stats.get("iters", 0) + it; stats["Q"] = max(stats.get("Q", 0), len(Q))
    return None


def spread(pts, k):
    if len(pts) <= k:
        return list(pts)
    step = len(pts) / k
    return [pts[int(i * step)] for i in range(k)]


# ---------------------------------------------------------------- direct laws over x
def fit_direct(obs, form, allq, stats):
    xs = [x for x, _ in obs.fit]

    def solve_on(Q):
        ys = [obs.y(q) for q in Q]
        if form == "L2":
            for t, s, v in X.enum_terms([("x", tuple(Q))], lambda t, i: X.ev_x(t, Q[i]), 4):
                if list(v) == ys:
                    yield {"form": "L2", "t": X._r(t), "size": s}
        else:
            for k, (a, b, p, q) in enumerate(X.guarded([("x", tuple(Q))], lambda t, i: X.ev_x(t, Q[i]), ys)):
                if k > NGUARD:
                    CUT[0] += 1
                    return
                yield {"form": "L4x", "a": X._r(a), "b": X._r(b), "p": X._r(p), "q": X._r(q)}
    return cegis(xs if allq else spread(xs, NQ), solve_on, obs, lambda x: [x], stats)


# ---------------------------------------------------------------- recursive laws over a progressive h
def chain(h, x):
    out, seen = [], set()
    u = x
    while u not in seen:
        seen.add(u)
        w = h(u)
        if w is None or w == u:
            break
        out.append(u); u = w
    return out


def base_of(h, obs):
    return [[repr(b), obs.y(b)] for b in sorted(X._all_bases(h, obs), key=repr)]


def fit_rec(obs, form, hname, allq, stats):
    h = loop2.UNARY[hname]
    xs = [x for x, _ in obs.fit]
    if not X.converging(h, [x for x, _ in obs.all]) or all(h(x) == x for x in xs):
        return None
    pts, _ = X.chain_points(h, xs)
    if not pts:
        return None
    base = base_of(h, obs)

    def solve_on(Q):
        ys = [obs.y(u) for u in Q]; rs = [obs.y(h(u)) for u in Q]
        if any(v is None for v in ys + rs):
            return
        leaves = [("u", tuple(Q)), ("r", tuple(rs))]
        ev = lambda t, i: X.ev_xr(t, Q[i], rs[i])
        if form == "L3":
            for t, s, v in X.enum_terms(leaves, ev, 4):
                if list(v) == ys and t != "u":
                    yield {"form": "L3", "h": hname, "t": X._r(t), "size": s, "base": base}
        else:
            for k, (a, b, p, q) in enumerate(X.guarded(leaves, ev, ys)):
                if k > NGUARD:
                    CUT[0] += 1
                    return
                yield {"form": "L4r", "h": hname, "a": X._r(a), "b": X._r(b), "p": X._r(p), "q": X._r(q), "base": base}
    return cegis(pts if allq else spread(pts, NQ), solve_on, obs, lambda x: chain(h, x), stats)


# ---------------------------------------------------------------- stage 1: hypothesis families ordered by MDL bound
def stage1(obs, dom, arm, stats):
    allq, order = arm == "EnoQ", arm != "EnoM"
    LD = S7.LD(obs)
    node = S7.tbits("x")
    hb = S7.math.log2(len(loop2.UNARY))
    dyn = S7.dynamics([x for x, _ in obs.all])
    prog = [h for h in loop2.UNARY if dyn[h] == "progressive"]
    fams = [(S7.TAG + node, "L2", None), (S7.TAG + 4 * node, "L4x", None)]
    if dom == "rel":
        fams.append((S7.TAG + 1 + node, "L1", None))
    for h in prog:
        bb = sum(S7.vbits(X._lit(k)) + S7.vbits(S7._tup(v)) for k, v in base_of(loop2.UNARY[h], obs))
        fams += [(S7.TAG + hb + bb + node, "L3", h), (S7.TAG + hb + bb + 4 * node, "L4r", h)]
    fams.sort(key=lambda f: f[0])
    best, best_l, log = None, LD, []
    for lb, form, h in fams:
        if order and lb >= best_l:
            log.append([form, h, round(lb, 1), "skipped"]); continue
        t0 = time.process_time()
        try:
            if form in ("L2", "L4x"):
                spec = fit_direct(obs, form, allq, stats)
            elif form == "L1":
                spec = X.fit_L1(obs)
            else:
                spec = fit_rec(obs, form, h, allq, stats)
        except MemoryError:
            spec = None; stats["memory_errors"] = stats.get("memory_errors", 0) + 1
            log.append([form, h, round(lb, 1), "MemoryError"]); continue
        l = S7.LT(spec) if spec else None
        log.append([form, h, round(lb, 1), round(l, 1) if l else None, round(time.process_time() - t0, 2)])
        if spec is not None and l < best_l:
            best, best_l = spec, l
    return best, log, dyn


def run(arm, dom, out):
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (2 * 2 ** 30, 2 * 2 ** 30))
    splits.guard(S7.PAIRS, S7.HASH, allow_eval=True)
    loop3.set_dom(dom)
    fams = [f for d, f in S7.PAIRS if d == dom]
    res, inv_log = {}, {}
    for seed in X.SEEDS:
        solved, cache = {}, {}

        def O(fam):
            if fam not in cache:
                cache[fam] = Z.ObsB(dom, fam, seed)
            return cache[fam]

        def accept_fn(obs):
            ld = S7.LD(obs)
            return lambda spec: S7.LT(spec, len(solved)) < ld

        for fam in fams:
            t0 = time.process_time(); obs = O(fam); q0 = obs.queries; stats = {}
            spec, log, dyn = stage1(obs, dom, arm, stats)
            c1 = round(time.process_time() - t0, 2)
            res[f"{fam}|{seed}"] = {"spec": spec, "L_T": round(S7.LT(spec), 1) if spec else None, "L_D": round(S7.LD(obs), 1),
                                   "stage": "1", "status": None, "dynamics": dyn, "families": log, "cegis": stats,
                                   "queries": obs.queries - q0, "cpu": c1, "cpu_stage1": c1}
            if spec is not None:
                solved[fam] = spec
            print(seed, fam.ljust(26), spec and spec["form"], spec and spec.get("h"), res[f"{fam}|{seed}"]["L_T"], c1, stats, flush=True)
        S7.later_stages(arm, dom, fams, seed, solved, res, O, accept_fn, False, inv_log)
    json.dump({"arm": arm, "dom": dom, "results": res, "invention": inv_log}, open(out, "w"), indent=1, default=str)


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2], sys.argv[3])
