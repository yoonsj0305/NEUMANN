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


def bottom_up(leaves, ev, k, cap=None, target=None, drop="all"):
    """the one bottom-up enumerator of L3 object terms (SR1 point 7: terms() and deep_complete() were two copies).
    leaves: [(name, value-vector)]; ev(t, i) evaluates term t on sample i. One term per value vector; the target, if
    given, is checked BEFORE de-duplication. drop = "all": skip vectors that are entirely None (pool use);
    "any": skip vectors with any None (completion use). Returns (found_term_or_None, size, list of (term, vec)), or
    ("CAP", ...) when the attempt cap is hit."""
    by = {0: list(leaves)}
    seen = {v for _, v in leaves}
    out = []
    n = 0
    nsamp = len(leaves[0][1])
    for s in range(1, k + 1):
        cur = []
        cands = [(op, p) for op in loop2.UNARY for p, _ in by[s - 1]]
        cands += [(op, p, q) for op in loop2.BINARY for s1 in range(s) for p, _ in by[s1] for q, _ in by[s - 1 - s1]]
        for t in cands:
            n += 1
            if cap is not None and n > cap:
                return "CAP", s, out
            v = tuple(ev(t, i) for i in range(nsamp))
            if target is not None and v == target:
                return t, s, out
            bad = all(x is None for x in v) if drop == "all" else any(x is None for x in v)
            if bad or v in seen:
                continue
            seen.add(v); cur.append((t, v))
        by[s] = cur
        out += cur
    return None, k, out


def terms(pairs, k):
    """two-variable terms over leaves u, r (size <= k), one per behaviour on probe pairs; leaves excluded"""
    leaves = [("u", tuple(u for u, _ in pairs)), ("r", tuple(r for _, r in pairs))]
    _, _, out = bottom_up(leaves, lambda t, i: ev2(t, pairs[i][0], pairs[i][1]), k, drop="all")
    return [t for t, _ in out]


def tsize(t):
    return 0 if t in ("u", "r", "x") else 1 + sum(tsize(c) for c in t[1:])


MEMO_CAP = 20000


def memo1(prog):
    cache = {}
    def f(v):
        if v not in cache:
            if len(cache) > MEMO_CAP:
                cache.clear()
            cache[v] = loop2.safe(prog, v, [])
        return cache[v]
    return f


def memo2(t):
    cache = {}
    def f(u, r):
        k = (u, r)
        if k not in cache:
            if len(cache) > MEMO_CAP:
                cache.clear()
            cache[k] = ev2(t, u, r)
        return cache[k]
    return f


def deep_complete(sv, ys, room, k_max=4, cap=150000):
    """terminal completion: bottom-up object terms over the stack slots (k = 1: x; k = 2: u = deeper slot, r = top),
    size <= k_max, target checked before de-duplication (the shared enumerator)"""
    k = len(sv[0])
    if k == 1:
        leaves = [("x", tuple(st[0] for st in sv))]
        ev = lambda t, i: loop2.safe(t, sv[i][0], [])
    else:
        leaves = [("u", tuple(st[0] for st in sv)), ("r", tuple(st[1] for st in sv))]
        ev = lambda t, i: ev2(t, sv[i][0], sv[i][1])
    t, s, _ = bottom_up(leaves, ev, min(k_max, room), cap=cap, target=tuple(ys), drop="any")
    if t is None or t == "CAP":
        return None
    return k, (memo1(t) if k == 1 else memo2(t)), s, t


class _Sent:
    """unique placeholder returned by a terminal-hole stub (never equal to a domain value)"""
    __slots__ = ("hole", "args")

    def __init__(self, hole, args):
        self.hole, self.args = hole, args


def make_sketch_fn(lib, max_combos):
    """SR1 (c): structural sketch binding. For a library combinator, non-terminal holes are filled from the pool in
    cost order (<= max_combos combinations); terminal holes -- found by output provenance: the final value of every
    example is the result of exactly one application of a stubbed hole -- get a data specification (captured
    arguments -> target) and are filled by terminal completion. Hole structures that are not terminal (a hole applied
    repeatedly inside a loop) cannot be bound this way (recorded limitation)."""
    import itertools as IT

    def fn(srch, sv, ys, room):
        if any(len(st) != 1 for st in sv):
            return None
        Pord = sorted(range(len(POOLS_CUR[0][0])), key=lambda i: srch.Pc[i])
        Qord = sorted(range(len(POOLS_CUR[0][1])), key=lambda j: srch.Qc[j])
        for comb, nP, nQ in lib:
            hs = M.holes(comb)
            for kT in (1, 2):
                for T in IT.combinations(hs, kT):
                    nonP = [h for h in hs if h not in T and h[0] == "P"]
                    nonQ = [h for h in hs if h not in T and h[0] == "Q"]
                    combos = []
                    for fp in IT.product(Pord[:24], repeat=len(nonP)):
                        for fq in IT.product(Qord[:24], repeat=len(nonQ)):
                            combos.append((sum(srch.Pc[i] for i in fp) + sum(srch.Qc[j] for j in fq), fp, fq))
                    combos.sort(key=lambda z: z[0])
                    for cfill, fp, fq in combos[:max_combos]:
                        Pb = [None] * nP; Qb = [None] * nQ
                        for h, i in zip(nonP, fp):
                            Pb[h[1]] = srch.P[i]
                        for h, j in zip(nonQ, fq):
                            Qb[h[1]] = srch.Q[j]
                        calls = []
                        for h in T:
                            if h[0] == "P":
                                Pb[h[1]] = (lambda h: lambda v: (calls.append(h), _Sent(h, (v,)))[1])(h)
                            else:
                                Qb[h[1]] = (lambda h: lambda u, r: (calls.append(h), _Sent(h, (u, r)))[1])(h)
                        groups = {h: ([], []) for h in T}
                        ok = True
                        for st, y in zip(sv, ys):
                            calls.clear()
                            srch.expanded += 1
                            out = M.run(comb, st[0], Pb, Qb)
                            if not isinstance(out, _Sent) or len(calls) != 1 or any(
                                    isinstance(a, _Sent) for a in out.args):
                                ok = False
                                break
                            groups[out.hole][0].append(out.args); groups[out.hole][1].append(y)
                        if not ok or any(not g[0] for g in groups.values()):
                            continue
                        terms_found = {}
                        for h, (args, yy) in groups.items():
                            r = deep_complete(tuple(args), yy, max(0, room - M.size(comb) - cfill))
                            if r is None or (h[0] == "P") != (r[0] == 1):
                                ok = False
                                break
                            terms_found[h] = r
                        if not ok:
                            continue
                        fpi = [None] * nP; fqi = [None] * nQ; cost = M.size(comb) + cfill
                        for h, i in zip(nonP, fp):
                            fpi[h[1]] = i
                        for h, j in zip(nonQ, fq):
                            fqi[h[1]] = j
                        for h, r in terms_found.items():
                            tok, sz = srch.register(*r)
                            cost += sz
                            (fpi if h[0] == "P" else fqi)[h[1]] = tok[1]
                        return LS.relabel(comb, fpi, fqi), cost
        return None
    return fn


def make_search(P, Q, lib, **kw):
    return LS.Search([memo1(p) for p in P], [loop2.size(p) for p in P], [memo2(t) for t in Q], [tsize(t) for t in Q],
                     lib=lib, **kw)


def af_inputs(dom, n=200, seed=7):
    """SR2 active falsification: inputs generated by sweeping the domain's size / structure parameters (policy seed
    and ranges differ from the evaluator's falsification search)"""
    import random as _r
    r = _r.Random(seed)
    out = []
    for k in range(n):
        if dom == "rel":
            m = r.randrange(5, 10)
            p = [1 / m, 2 / m, 0.25, 0.5][k % 4]
            out.append((m, sum(1 << (i * m + j) for i in range(m) for j in range(m) if r.random() < p)))
        elif dom == "nat":
            out.append(int(10 ** (r.random() * 5)))
        else:
            p = [0, .3, .6, .9][k % 4]; a = []
            for _ in range(r.randrange(0, 21)):
                a.append(a[-1] if a and r.random() < p else r.randrange(4))
            out.append(tuple(a))
    return out


AF_STATE = {"labels": {}, "queries": 0, "refuted": 0, "inputs": None, "ref": None}


def accept(srch, prog, task):
    """policy-observable acceptance: train (searched), test, valid; with SR2 AF also the self-generated falsification
    inputs, labelled by queries (counted once each). A counterexample joins the task's observed data (valid part).
    Audit and kernel remain evaluator-only."""
    e = srch.expand(prog)
    for part in ("test", "valid"):
        for x, y in task[part]:
            if M.run(e, x, srch.P, srch.Q) != y:
                return False, part
    if FLAGS.get("af") and AF_STATE["inputs"] is not None:
        for x in AF_STATE["inputs"]:
            if x not in AF_STATE["labels"]:
                AF_STATE["queries"] += 1
                try:
                    AF_STATE["labels"][x] = AF_STATE["ref"](x)
                except Exception:
                    AF_STATE["labels"][x] = None
            y = AF_STATE["labels"][x]
            if y is None:
                continue
            if M.run(e, x, srch.P, srch.Q) != y:
                AF_STATE["refuted"] += 1
                task["valid"].append((x, y))
                return False, "falsification"
    return True, None


def attempt(dom, fam, seed, lib, budget, max_cost, budget2=100000, max_cost2=24, n_rel=300, n_deep=400):
    """stage 1: M0 synthesis with the synthesis-time oracle Y (queries counted). If the cheapest program is
    oracle-relative, stage 2: oracle-free M0 synthesis restricted to the pieces (pool references) stage 1 used.
    Generic two-stage rule; it does not say how the oracle is to be eliminated."""
    ref = S.FAMILIES[dom][fam]
    task = S.make_task(loop2.DOM, ref, f"{seed}:{fam}")
    P, Q, _ = POOLS[dom]
    POOLS_CUR[0] = (P, Q)
    AF_STATE.update({"labels": {}, "queries": 0, "refuted": 0, "ref": ref,
                     "inputs": af_inputs(dom) if FLAGS.get("af") else None})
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
    if FLAGS.get("stage0"):
        # SR2 change 1: cheapest-first resource schedule -- oracle-free synthesis first; the query stage only if it
        # fails (generic; no problem-specific rule)
        s0 = make_search(P, Q, lib, budget=FLAGS["stage0"], max_cost=max_cost)
        s0.accept_fn = lambda p: accept(s0, p, task)[0]
        p0, c0 = s0.solve(xs, ys)
        if p0 is not None and accept(s0, p0, task)[0]:
            comb, fp, fq = LS.abstract(s0.expand(p0))
            rec = {"domain": dom, "family": fam, "seed": seed, "stage0_expanded": s0.expanded, "stage0_rejected": s0.rejected,
                   "stage1_expanded": 0, "queries": 0, "af_queries": AF_STATE["queries"], "af_refuted": AF_STATE["refuted"],
                   "cpu": round(time.process_time() - t0, 2), "found": True, "cost": c0, "prog": repr(p0), "accepted": True,
                   "comb": repr(comb), "comb_size": M.size(comb), "fills_P": [name(s0, "P", i) for i in fp],
                   "fills_Q": [name(s0, "Q", j) for j in fq],
                   "used_lib": sorted({t[1] for t in p0 if type(t) is tuple and t[0] == "L"})}
            return rec, ((comb, len(fp), len(fq)), fp, fq)
        stage0_info = {"stage0_expanded": s0.expanded, "stage0_rejected": s0.rejected}
    else:
        stage0_info = {}
    s1 = make_search(P, Q, lib, budget=budget, max_cost=max_cost, oracle=True)
    s1.want = n_rel
    s1.deep_fn, s1.deep_left = deep_complete, n_deep
    if FLAGS["sketch_lib"]:
        s1.sketch_fn, s1.sketch_left = make_sketch_fn(FLAGS["sketch_lib"], FLAGS["sketch_combos"]), FLAGS["n_sketch"]
    s1.oracle_fn = oracle                # per example, the oracle never answers the example's own input
    s1.accept_fn = lambda p: accept(s1, p, task)[0]
    try:
        s1.solve(xs, ys)
    finally:
        M.ORACLE[0] = None
    sols = s1.found
    TERMS_CUR[:] = s1.terms
    rec = {**stage0_info, "domain": dom, "family": fam, "seed": seed, "stage1_expanded": s1.expanded, "stage1_rejected": s1.rejected,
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
    if FLAGS["qrel_verify"]:
        # SR1 (a): the same policy-observable acceptance as for oracle-free programs -- run the oracle-relative
        # program on the test and valid inputs (the oracle never answers the input itself; queries counted)
        def qrel_ok(p1):
            e1 = s1.expand(p1)
            for part in ("test", "valid"):
                for x, y in task[part]:
                    M.ORACLE[0] = lambda v, x=x: None if v == x else oracle(v)
                    try:
                        out = M.run(e1, x, s1.P, s1.Q)
                    finally:
                        M.ORACLE[0] = None
                    if out != y:
                        return False
            return True
        n_before = len(clos)
        clos = [(p, c) for p, c in clos if qrel_ok(p)]
        rec["qrel_rejected"] = n_before - len(clos)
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
    rec["stage1_if_evals"] = s1.if_evals
    rec["af_queries"] = AF_STATE["queries"]
    rec["af_refuted"] = AF_STATE["refuted"]
    rec["stage1_sketch_calls"] = s1.sketch_calls
    rec["stage1_deep_calls"] = s1.deep_calls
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


FLAGS = {"stage0": None, "af": False, "qrel_verify": False, "sketch_lib": None, "n_sketch": 300, "sketch_combos": 2000}
POOLS_CUR = [None]
TERMS_CUR = []
LOG = lambda m: print(m, flush=True)
POOLS = {}


def init(dom, sP, sQ):
    loop3.set_dom(dom)
    POOLS[dom] = pools(sP, sQ)
    return POOLS[dom]
