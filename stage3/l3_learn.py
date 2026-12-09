"""L3-SR0 dev harness: object pools, per-failure M0 synthesis, abstraction, acquisition, library reuse.
Learner side: does not import l3_ref.py; uses no domain or task names in decisions (names only label the output).
"""
import json, sys, time, random, resource
import loop2, loop3, loop3_suite as S
import l3_m0 as M, l3_search as LS


def pools(sP=3, sQ=2, n_probe=40, seed=0):
    rp = random.Random(seed)
    probes = [loop2.DOM["inp"]["probe"](rp) for _ in range(n_probe)]
    P = loop3.small_programs(list(loop2.UNARY), [], probes, k=sP)
    pairs = [(rp.choice(probes), rp.choice(probes)) for _ in range(n_probe)]
    Q = terms(pairs, sQ)
    return P, Q, probes


def ev2(t, u, r):
    if t == "u":
        return u
    if t == "r":
        return r
    try:
        if len(t) == 2:
            a = ev2(t[1], u, r)
            v = None if a is None else loop2.UNARY[t[0]](a)
        else:
            a, b = ev2(t[1], u, r), ev2(t[2], u, r)
            v = None if a is None or b is None else loop2.BINARY[t[0]](a, b)
    except Exception:
        return None
    return None if v is None or loop2.DOM["big"](v) else v


def terms(pairs, k):
    """two-variable terms over leaves u, r (size <= k), one per behaviour on probe pairs; leaves excluded"""
    by = {0: [("u", tuple(u for u, _ in pairs)), ("r", tuple(r for _, r in pairs))]}
    seen = {v for _, v in by[0]}
    out = []
    for s in range(1, k + 1):
        cur = []
        for op in loop2.UNARY:
            for p, _ in by[s - 1]:
                t = (op, p)
                v = tuple(ev2(t, u, r) for u, r in pairs)
                if all(x is None for x in v) or v in seen:
                    continue
                seen.add(v); cur.append((t, v))
        for op in loop2.BINARY:
            for s1 in range(0, s):
                for p, _ in by[s1]:
                    for q, _ in by[s - 1 - s1]:
                        t = (op, p, q)
                        v = tuple(ev2(t, u, r) for u, r in pairs)
                        if all(x is None for x in v) or v in seen:
                            continue
                        seen.add(v); cur.append((t, v))
        by[s] = cur
        out += [t for t, _ in cur]
    return out


def tsize(t):
    return 0 if t in ("u", "r", "x") else 1 + sum(tsize(c) for c in t[1:])


def memo1(prog):
    cache = {}
    def f(v):
        if v not in cache:
            if len(cache) > 20000:
                cache.clear()
            cache[v] = loop2.safe(prog, v, [])
        return cache[v]
    return f


def memo2(t):
    cache = {}
    def f(u, r):
        k = (u, r)
        if k not in cache:
            if len(cache) > 20000:
                cache.clear()
            cache[k] = ev2(t, u, r)
        return cache[k]
    return f


def deep_complete(sv, ys, room, k_max=4, cap=150000):
    """bottom-up object terms over the stack slots (leaves u = deeper slot, r = top for k = 2; x for k = 1), size <=
    k_max, one per value vector on the examples, target checked before de-duplication"""
    k = len(sv[0])
    target = tuple(ys)
    if k == 1:
        leaves = [("x", tuple(st[0] for st in sv))]
    else:
        leaves = [("u", tuple(st[0] for st in sv)), ("r", tuple(st[1] for st in sv))]
    by = {0: leaves}
    seen = {v for _, v in leaves}
    n = 0
    def ev(t, vals):
        if k == 1:
            return loop2.safe(t, vals[0], [])
        return ev2(t, vals[0], vals[1])
    for s in range(1, min(k_max, room) + 1):
        cur = []
        cands = [((op, p), None) for op in loop2.UNARY for p, _ in by[s - 1]]
        cands += [((op, p, q), None) for op in loop2.BINARY for s1 in range(s) for p, _ in by[s1] for q, _ in by[s - 1 - s1]]
        for t, _ in cands:
            n += 1
            if n > cap:
                return None
            v = tuple(ev(t, st) for st in sv)
            if v == target:
                fn = memo1(t) if k == 1 else memo2(t)
                return k, fn, s, t
            if any(x is None for x in v) or v in seen:
                continue
            seen.add(v); cur.append((t, v))
        by[s] = cur
    return None


def make_search(P, Q, lib, **kw):
    return LS.Search([memo1(p) for p in P], [loop2.size(p) for p in P], [memo2(t) for t in Q], [tsize(t) for t in Q],
                     lib=lib, **kw)


def accept(srch, prog, task):
    """policy-observable acceptance: train (searched), test, valid. Audit and kernel are evaluator-only."""
    for part in ("test", "valid"):
        for x, y in task[part]:
            if M.run(srch.expand(prog), x, srch.P, srch.Q) != y:
                return False, part
    return True, None


def attempt(dom, fam, seed, lib, budget, max_cost, budget2=100000, max_cost2=24, n_rel=300, n_deep=400):
    """stage 1: M0 synthesis with the synthesis-time oracle Y (queries counted). If the cheapest program is
    oracle-relative, stage 2: oracle-free M0 synthesis restricted to the pieces (pool references) stage 1 used.
    Generic two-stage rule; it does not say how the oracle is to be eliminated."""
    ref = S.FAMILIES[dom][fam]
    task = S.make_task(loop2.DOM, ref, f"{seed}:{fam}")
    P, Q, _ = POOLS[dom]
    POOLS_CUR[0] = (P, Q)
    q = {"n": 0}
    observed = {x: y for p in ("train", "test", "valid") for x, y in task[p]}
    def oracle(v):
        if v not in observed:
            q["n"] += 1
            try:
                observed[v] = ref(v)
            except Exception:
                observed[v] = None
        return observed[v]
    xs, ys = [x for x, _ in task["train"]], [y for _, y in task["train"]]
    t0 = time.process_time()
    s1 = make_search(P, Q, lib, budget=budget, max_cost=max_cost, oracle=True)
    s1.want = n_rel
    s1.deep_fn, s1.deep_left = deep_complete, n_deep
    s1.oracle_fn = oracle                # per example, the oracle never answers the example's own input
    s1.accept_fn = lambda p: accept(s1, p, task)[0]
    try:
        s1.solve(xs, ys)
    finally:
        M.ORACLE[0] = None
    sols = s1.found
    TERMS_CUR[:] = s1.terms
    rec = {"domain": dom, "family": fam, "seed": seed, "stage1_expanded": s1.expanded, "stage1_rejected": s1.rejected,
           "stage1_cpu": round(time.process_time() - t0, 2), "stage1_solutions": len(sols), "queries": q["n"]}
    # closability (generic): an oracle-relative program can only be replaced by a finite computation if, for every
    # training input, the set of points it queries -- chased through the same program -- is finite. Measured by
    # running the program on its own query points with the real oracle (queries counted). Ranking signal only.
    def closable(p1, cap=256):
        e1 = s1.expand(p1)
        for x in xs:
            todo, seen = [x], {x}
            while todo:
                u = todo.pop()
                asked, selfq = [], []
                def spy(v):
                    if v == u:                   # a self-query marks a base point (its value must be observed)
                        selfq.append(v)
                        return None
                    asked.append(v)
                    return oracle(v)
                M.ORACLE[0] = spy
                try:
                    out = M.run(e1, u, s1.P, s1.Q)
                finally:
                    M.ORACLE[0] = None
                if out is None and u != x and not selfq:   # defined wherever the chase leads, except base points
                    return False
                for v in asked:
                    if v not in seen:
                        seen.add(v); todo.append(v)
                        if len(seen) > cap:
                            return False
        return True
    rel = [(p, c) for p, c in sols if LS.uses_oracle(s1.expand(p))]
    clos = [(p, c) for p, c in rel if closable(p)]
    rec.update({"stage1_oracle_relative": len(rel), "stage1_closable": len(clos), "queries": q["n"]})
    LOG(f"  stage1: {len(sols)} solutions, {len(rel)} oracle-relative, {len(clos)} closable, deep {s1.deep_calls}, "
        f"cpu {time.process_time() - t0:.1f}")
    order = [(p, c) for p, c in sols if not LS.uses_oracle(s1.expand(p))] + clos
    prog, srch, tried = None, s1, []
    for p1, c1 in order:
        e1 = s1.expand(p1)
        if not LS.uses_oracle(e1):
            ok, _ = accept(s1, p1, task)
            if ok:
                prog, cost = p1, c1
                break
            continue
        allowed = frozenset(LS.pieces(e1))
        if allowed in tried or not allowed:
            continue
        tried.append(allowed)
        s2 = LS.Search(s1.P, s1.Pc, s1.Q, s1.Qc, budget=budget2, max_cost=max_cost2, allowed=allowed, lib=lib)
        s2.want = 5
        s2.accept_fn = lambda p, s2=s2: accept(s2, p, task)[0]
        s2.solve(xs, ys)
        LOG(f"  stage2 try {len(tried)} pieces {[name(s1, a[0], a[1]) for a in allowed]}: {len(s2.found)} found, "
            f"{s2.expanded} evals")
        rec["stage2_expanded"] = rec.get("stage2_expanded", 0) + s2.expanded
        for p2, c2 in s2.found:
            if accept(s2, p2, task)[0]:
                prog, cost, srch = p2, c2, s2
                rec["stage1_prog"] = repr(p1)
                break
        if prog is not None:
            break
    rec["stage2_tried"] = len(tried)
    rec["cpu"] = round(time.process_time() - t0, 2)
    rec["found"] = prog is not None
    if prog is None:
        return rec, None
    ok, why = accept(srch, prog, task)
    comb, fp, fq = LS.abstract(srch.expand(prog))
    used_lib = sorted({t[1] for t in prog if type(t) is tuple and t[0] == "L"})
    rec.update({"cost": cost, "prog": repr(prog), "accepted": ok, "reject_part": why, "comb": repr(comb),
                "comb_size": M.size(comb), "fills_P": [name(srch, "P", i) for i in fp], "fills_Q": [name(srch, "Q", j) for j in fq],
                "used_lib": used_lib})
    return rec, ((comb, len(fp), len(fq)), fp, fq) if ok else None


def name(srch, kind, i):
    base = POOLS_CUR[0][0] if kind == "P" else POOLS_CUR[0][1]
    if i < len(base):
        return repr(base[i])
    for kk, ii, t in srch.terms + TERMS_CUR:
        if kk == kind and ii == i:
            return repr(t)
    return "?"


POOLS_CUR = [None]
TERMS_CUR = []
LOG = lambda m: print(m, flush=True)
POOLS = {}


def init(dom, sP, sQ):
    loop3.set_dom(dom)
    POOLS[dom] = pools(sP, sQ)
    return POOLS[dom]
