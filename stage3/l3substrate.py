"""AR49: a self-reference structure acquired without a given solution form (contract results/L3/L3_AR49_CONTRACT.md).

Nothing here names recursion, a measure that decreases, a domain size, or a number of self-references.
What is given is a general substrate, the same for every domain:
  Q  quantities: the task's own observation table Y read at a transformed input, Y(s(x)), for the domain's own L2
     terms s (size <= 2). The table is data the engine already holds; reading it at another point is a lookup.
  R  relations: y(x) = h(x, q1(x), .., qk(x)) over quantities, h a term of the domain's own operations (size <= 3),
     matched relationally on observed points (the C1 step), k = 1 then 2.
  E  executability: a relation that reads Y at s(x) predicts a new x only if unfolding it ends. Whether it ends is
     checked, not assumed: from every checked input (observed + the engine's larger-scale refutation inputs) the
     transform chain must reach a FIXED POINT (s(z) = z) without cycling, and the fixed points reached (the bases)
     must be few (<= BMAX) and observed. Points where some s_i(x) = x are bases (their label is data).
  V  verification: every observation reproduced; fresh points at larger scale asked and compared.
Execution unfolds the relation with one shared memo (no repeated sub-computation).
Probe: the lowest-description-length inputs of the domain (the engine's encoding length vbits), asked once; every
hypothesis reads the same observations (no per-hypothesis queries). Fresh verification: at least one point, then as
many as the query cap still allows (up to 3)."""
import itertools, time
import loop2, l3s5_axiom as X, l3s7_axiom as S7

T_SIZE, H_SIZE, BMAX, STEPS, NODES = 2, 3, 4, 1 << 18, 400000
CONF = {"probe": 6, "pairs": 5, "verify": 1, "verify_max": 3, "refs": 2, "larger": 8}
_T = {}


def _big(v):
    try:
        return loop2.DOM["big"](v)
    except Exception:
        return False


def ev(t, env):
    if isinstance(t, str):
        return env[t]
    try:
        if len(t) == 2:
            a = ev(t[1], env)
            v = None if a is None else loop2.UNARY[t[0]](a)
        else:
            a = ev(t[1], env)
            b = None if a is None else ev(t[2], env)
            v = None if b is None else loop2.BINARY[t[0]](a, b)
    except Exception:
        return None
    return None if v is None or _big(v) else v


def _check_inputs(dom):
    if dom == "nat":
        return list(range(0, 300)) + [997, 4096, 65537, 99991]
    import l3transfer as TR
    return TR._universe(4) + [l for n in (9, 14) for l in TR._sample_lists(n, 10, f"C{n}")]


def transforms(dom):
    if dom not in _T:
        pts = _check_inputs(dom)
        out, seen = [], set()
        for t, s in S7.syntactic_terms(["x"], T_SIZE):
            if t == "x":
                continue
            key = tuple(ev(t, {"x": p}) for p in pts)
            if key in seen or all(k == p for k, p in zip(key, pts)):
                continue
            seen.add(key); out.append((t, s))
        _T[dom] = out
    return _T[dom]


def chain_end(s, x):
    """the fixed point the chain x, s(x), s(s(x)), .. reaches, or None (cycle, undefined, too long)"""
    seen, cur = set(), x
    for _ in range(STEPS):
        n = ev(s, {"x": cur})
        if n is None:
            return None
        if n == cur:
            return cur
        if n in seen:
            return None
        seen.add(cur); cur = n
    return None


def terminating(s, pts):
    bases = set()
    for p in pts:
        b = chain_end(s, p)
        if b is None:
            return None
        bases.add(b)
        if len(bases) > BMAX:
            return None
    return bases


def predictor(spec):
    ss = [X._lit(s) for s in spec["s"]]
    h = X._lit(spec["h"])
    base = {S7._tup(k) if isinstance(k, list) else k: S7._tup(v) if isinstance(v, list) else v for k, v in spec["base"]}
    names = [f"r{i + 1}" for i in range(len(ss))]
    memo = dict(base)

    def f(x):
        if isinstance(x, list):
            x = tuple(x)
        stack, nodes = [x], 0
        while stack:
            z = stack[-1]
            if z in memo:
                stack.pop(); continue
            kids = [ev(s, {"x": z}) for s in ss]
            if any(k is None for k in kids) or any(k == z for k in kids):
                return None                                   # an unobserved base or an undefined step
            miss = [k for k in kids if k not in memo]
            if miss:
                nodes += len(miss)
                if nodes > NODES or len(stack) > NODES:
                    return None
                stack.extend(miss); continue
            v = ev(h, dict(zip(names, (memo[k] for k in kids)), u=z))
            if v is None:
                return None
            memo[z] = v; stack.pop()
        return memo.get(x)
    f.memo = memo                                             # AR51: distinct sub-computations = execution cost
    return f


def spec_of(ss, h, base, size):
    enc = lambda v: list(v) if isinstance(v, tuple) else v
    return {"form": "SELF", "s": [X._r(s) for s in ss], "h": X._r(h), "base": [[enc(k), enc(v)] for k, v in sorted(base.items(), key=repr)],
            "size": size}


# ---------------------------------------------------------------- relations over quantities (C1 step, k leaves)
def _relate(vecs, ys, need):
    """terms h over the leaves (size <= H_SIZE) that reproduce ys on every pair and use every leaf in need:
    observational-equivalence representatives first, then the other members of a matched class"""
    n = len(ys)
    U, B = loop2.UNARY, loop2.BINARY
    lv = {0: {}}
    for name, v in vecs.items():
        lv[0].setdefault(v, name)
    allv = dict((v, t) for v, t in lv[0].items())
    found = []

    def ok(t):
        r = repr(t)
        return all(f"'{l}'" in r or t == l for l in need)

    def ap(op, *vs):
        out = []
        for i in range(n):
            try:
                a = U[op](vs[0][i]) if len(vs) == 1 else B[op](vs[0][i], vs[1][i])
            except Exception:
                return None
            if a is None or _big(a):
                return None
            out.append(a)
        return tuple(out)
    if ys in allv and ok(allv[ys]):
        found.append(allv[ys])
    for s in range(1, H_SIZE + 1):
        cur = {}
        for v, t in lv[s - 1].items():
            for op in U:
                w = ap(op, v)
                if w is not None and w not in allv and w not in cur:
                    cur[w] = (op, t)
        for a in range(s):
            for v1, t1 in lv[a].items():
                for v2, t2 in lv[s - 1 - a].items():
                    for op in B:
                        w = ap(op, v1, v2)
                        if w is not None and w not in allv and w not in cur:
                            cur[w] = (op, t1, t2)
        lv[s] = cur; allv.update(cur)
        if ys in cur and ok(cur[ys]):
            found.append(cur[ys])
    for t in found:
        yield t
    if not any(ys == v for v in allv):
        return
    seen = set(repr(t) for t in found)                   # the matched class's other members (the pairs do not
    leaves = sorted(vecs)                                #  decide which member holds where a chain leaves them)
    for t, s in S7.syntactic_terms(leaves, H_SIZE):
        if repr(t) in seen or not ok(t):
            continue
        good = True
        for i in range(n):
            if ev(t, {k: vecs[k][i] for k in leaves}) != ys[i]:
                good = False; break
        if good:
            yield t


def _tsize(t):
    return 0 if isinstance(t, str) else 1 + sum(_tsize(c) for c in t[1:])


def _low(dom, k):
    if dom == "nat":
        pool = list(range(0, 64))
    else:
        import l3transfer as TR
        pool = TR._universe(3)
    return sorted(pool, key=lambda v: (S7.vbits(v), repr(v)))[:k]


def _known(obs, dom):
    out = {x: y for x, y in obs.all if y is not None}
    out.update({x: y for x, y in obs.known.items() if y is not None})
    typ = int if dom == "nat" else tuple
    return {x: y for x, y in out.items() if isinstance(x, typ) and not isinstance(x, bool) and isinstance(y, typ)}


def experience(lib):
    """AR50: what earlier discoveries say about the next one (the engine's own SELF laws in its library):
    how often each transform and each number of references was used, and the relations found"""
    import collections
    specs = [e[1] if isinstance(e, tuple) else e.get("spec") for e in lib or []]
    laws = [S7._norm(v) for v in specs if isinstance(v, dict) and v.get("form") == "SELF"]
    return {"laws": len(laws), "t": collections.Counter(s for L in laws for s in L["s"]),
            "k": collections.Counter(len(L["s"]) for L in laws), "h": [(len(L["s"]), L["h"]) for L in laws]}


def _past_relations(exp, k, vecs, ys, names):
    """relations of earlier laws with the same number of references (both leaf orders), checked on the pairs"""
    seen = set()
    for kk, h in exp["h"]:
        if kk != k:
            continue
        t = X._lit(h)
        cands = [t]
        if k == 2:
            cands.append(X._lit(h.replace("'r1'", "'#'").replace("'r2'", "'r1'").replace("'#'", "'r2'")))
        for c in cands:
            if repr(c) in seen:
                continue
            seen.add(repr(c))
            if all(ev(c, {**{n: vecs[n][i] for n in names}, "u": vecs["u"][i]}) == ys[i] for i in range(len(ys))):
                yield c


def discover(obs, cpu_budget, dom, larger, exp=None):
    """returns (spec, info) or (None, info). exp (AR50): experience from earlier discoveries orders the search
    (numbers of references, transforms, relations tried first); nothing is added to the substrate"""
    t0 = time.process_time()
    info = {"probe_queries": 0, "pair_queries": 0, "base_queries": 0, "verify_queries": 0, "combos_tried": 0, "relations_tried": 0}

    def ask(x, key):
        info[key] += 1
        return obs.y(x)
    for x in _low(dom, CONF["probe"]):
        if x not in obs.known and ask(x, "probe_queries") is None:
            break
    K = _known(obs, dom)
    pts = list(K) + list(larger(dom, list(K), CONF["larger"]))
    T = []
    for s, sz in transforms(dom):
        b = terminating(s, pts)
        if b is not None:
            T.append((s, sz, b))
    info["terminating"] = [X._r(s) for s, _, _ in T]
    info["n_transforms"] = len(transforms(dom))
    ks = list(range(1, CONF["refs"] + 1))
    if exp and exp["laws"]:
        info["experience_laws"] = exp["laws"]
        ks.sort(key=lambda k: (-exp["k"][k], k))
    for k in ks:
        if exp and exp["laws"]:
            combos = sorted(itertools.combinations(T, k),
                            key=lambda c: (-sum(1 for e in c if exp["t"][X._r(e[0])]), -sum(exp["t"][X._r(e[0])] for e in c), sum(e[1] for e in c)))
        else:
            combos = sorted(itertools.combinations(T, k), key=lambda c: sum(e[1] for e in c))
        for combo in combos:
            if time.process_time() - t0 > cpu_budget:
                info["reason"] = "cpu budget"; info["cpu"] = round(time.process_time() - t0, 3); return None, info
            info["combos_tried"] += 1
            ss = [e[0] for e in combo]
            K = _known(obs, dom)
            xs = sorted(K, key=lambda v: (S7.vbits(v), repr(v)))
            pairs = []
            for x in xs:
                kids = [ev(s, {"x": x}) for s in ss]
                if any(c is None or c == x for c in kids):
                    continue
                if all(c in K for c in kids):
                    pairs.append((x, K[x], [K[c] for c in kids]))
            if len(pairs) < CONF["pairs"]:                   # every hypothesis reads the same observations
                continue                                     # (no per-hypothesis queries)
            names = [f"r{i + 1}" for i in range(k)]
            vecs = {"u": tuple(p[0] for p in pairs)}
            for i, nm in enumerate(names):
                vecs[nm] = tuple(p[2][i] for p in pairs)
            ys = tuple(p[1] for p in pairs)
            bases = set().union(*(e[2] for e in combo))
            rel = _relate(vecs, ys, names)
            if exp and exp["laws"]:
                rel = itertools.chain(_past_relations(exp, k, vecs, ys, names), rel)
            for h in rel:
                info["relations_tried"] += 1
                if time.process_time() - t0 > cpu_budget:
                    break
                base = {}
                for b in bases:
                    y = K.get(b)
                    if y is None:
                        y = ask(b, "base_queries")
                        if y is None:
                            break
                        K[b] = y
                    base[b] = y
                if len(base) < len(bases):
                    break
                spec = spec_of(ss, h, base, sum(e[1] for e in combo) + _tsize(h))
                p = predictor(spec)
                K2 = _known(obs, dom)
                if not all(p(x) == y for x, y in K2.items()):
                    continue
                ok, used = True, 0                            # fresh points: at least verify, then whatever the
                for x in larger(dom, list(K2), 32):           # cap still allows (up to verify_max)
                    if used >= CONF["verify_max"]:
                        break
                    if x in K2:
                        continue
                    y = ask(x, "verify_queries")
                    if y is None:
                        info["verify_queries"] -= 1
                        if used < CONF["verify"]:
                            ok = False
                        break
                    used += 1
                    if p(x) != y:
                        ok = False; break
                if ok and used >= CONF["verify"]:
                    info.update(cpu=round(time.process_time() - t0, 3), refs=k, s=[X._r(s) for s in ss], h=X._r(h), bases=len(base))
                    return spec, info
                break
    info["cpu"] = round(time.process_time() - t0, 3)
    return None, info


# ---------------------------------------------------------------- AR51: improving an acquired law (consolidation)
def cost(spec, pts):
    """execution cost: distinct sub-computations needed to evaluate the law on pts (one shared memo), and the values"""
    p = predictor(spec)
    n0 = len(p.memo)
    vals = {}
    for x in pts:
        vals[x] = p(x)
    return len(p.memo) - n0, vals


def _unfold_nodes(ss, pts):
    """the same count for the transforms alone (no relation): what any law over this combination must compute"""
    seen, stack = set(), list(pts)
    while stack:
        z = stack.pop()
        if z in seen:
            continue
        seen.add(z)
        if len(seen) > NODES:
            return NODES
        for s in ss:
            k = ev(s, {"x": z})
            if k is not None and k != z and k not in seen:
                stack.append(k)
    return len(seen)


GATE = 64


def improve(spec, dom, larger, cpu_budget):
    """the substrate applied to an acquired law: the law itself is the observation table (no task query); another
    combination of transforms whose unfolding is cheaper is searched with the same relation and termination steps;
    accepted only if it reproduces the law on every check point and at larger scale and costs <= half.
    The original law is kept inside the result (equiv_of) with the evidence; nothing is deleted."""
    t0 = time.process_time()
    spec = S7._norm(spec)
    chk = _check_inputs(dom)
    big = list(larger(dom, chk[:64], 8))
    c0, vbig = cost(spec, big)
    info = {"cost_before": c0, "combos_tried": 0, "relations_tried": 0}
    p0 = predictor(spec)
    K = {x: p0(x) for x in chk}
    K = {x: y for x, y in K.items() if y is not None}
    K.update({x: y for x, y in vbig.items() if y is not None})
    if c0 <= GATE * len(big):                              # nothing worth removing: at most GATE sub-computations a point
        info["reason"] = "cheap"; info["cpu"] = round(time.process_time() - t0, 3); return None, info
    if len(K) < len(chk) // 2:
        info["reason"] = "law undefined on the check points"; info["cpu"] = round(time.process_time() - t0, 3); return None, info
    pts = list(K)
    T = [(s, sz, b) for s, sz in transforms(dom) if (b := terminating(s, pts)) is not None]
    cands = []
    for k in range(1, CONF["refs"] + 1):
        for combo in itertools.combinations(T, k):
            est = _unfold_nodes([e[0] for e in combo], big)
            if est * 2 <= c0:
                cands.append((est, sum(e[1] for e in combo), combo))
    cands.sort(key=lambda c: (c[0], c[1]))
    info["cheaper_combos"] = len(cands)
    xs = sorted((x for x in K if x not in vbig), key=lambda v: (S7.vbits(v), repr(v)))
    for est, _, combo in cands:
        if time.process_time() - t0 > cpu_budget:
            info["reason"] = "cpu budget"; break
        info["combos_tried"] += 1
        ss = [e[0] for e in combo]
        pairs = []
        for x in xs:
            kids = [ev(s, {"x": x}) for s in ss]
            if any(c is None or c == x for c in kids) or not all(c in K for c in kids):
                continue
            pairs.append((x, K[x], [K[c] for c in kids]))
            if len(pairs) >= 24:
                break
        if len(pairs) < CONF["pairs"]:
            continue
        names = [f"r{i + 1}" for i in range(len(ss))]
        vecs = {"u": tuple(p[0] for p in pairs)}
        for i, nm in enumerate(names):
            vecs[nm] = tuple(p[2][i] for p in pairs)
        ys = tuple(p[1] for p in pairs)
        bases = set().union(*(e[2] for e in combo))
        if not all(b in K for b in bases):
            continue
        for h in _relate(vecs, ys, names):
            info["relations_tried"] += 1
            cand = spec_of(ss, h, {b: K[b] for b in bases}, sum(e[1] for e in combo) + _tsize(h))
            p1 = predictor(cand)
            if not all(p1(x) == y for x, y in K.items()):
                continue
            c1, _ = cost(cand, big)
            if c1 * 2 > c0:
                continue
            cand["equiv_of"] = spec
            cand["improvement"] = {"cost_before": c0, "cost_after": c1, "agreed_points": len(K)}
            info.update(cost_after=c1, s=cand["s"], h=cand["h"], cpu=round(time.process_time() - t0, 3))
            return cand, info
    info["cpu"] = round(time.process_time() - t0, 3)
    return None, info


# ---------------------------------------------------------------- AR52: evidence scope by competing structures
def _competing(H, K, dom):
    """the answer's competitors: other relations over the SAME quantities that reproduce the same observations
    (the substrate's relation step). Returns (functions, info) or None if the answer is not relational."""
    if H.get("form") == "C1" and isinstance(H.get("concept"), dict):
        z = S7.predictor(S7._norm(H["concept"]))
        t = X._lit(H["t"])
        rows = []
        for x, y in K.items():
            r = z(x)
            if r is not None:
                rows.append((x, r, y))
        if len(rows) < CONF["pairs"]:
            return None
        vecs = {"u": tuple(a for a, _, _ in rows), "r": tuple(b for _, b, _ in rows)}
        ys = tuple(c for _, _, c in rows)
        mk = lambda c: (lambda x: (lambda r: None if r is None else ev(c, {"u": x, "r": r}))(z(x)))
        return t, vecs, ys, ["r"], mk
    if H.get("form") == "SELF":
        ss = [X._lit(s) for s in H["s"]]
        names = [f"r{i + 1}" for i in range(len(ss))]
        rows = []
        for x, y in K.items():
            kids = [ev(s, {"x": x}) for s in ss]
            if any(k is None or k == x for k in kids) or not all(k in K for k in kids):
                continue
            rows.append((x, [K[k] for k in kids], y))
        if len(rows) < CONF["pairs"]:
            return None
        vecs = {"u": tuple(a for a, _, _ in rows)}
        for i, n in enumerate(names):
            vecs[n] = tuple(b[i] for _, b, _ in rows)
        ys = tuple(c for _, _, c in rows)
        mk = lambda c: predictor(dict(H, h=X._r(c)))
        return X._lit(H["h"]), vecs, ys, names, mk
    return None


def discriminate(H, obs, dom, larger, max_q=2, max_comp=64):
    """keep an answer only where the observations decide it: find the competing structures, look for an input where
    they disagree (low inputs, then larger-scale ones), ask it, keep what the label supports; if inputs that still
    separate them remain and no query is left, give no answer (the knowledge of the session is unaffected)."""
    K = _known(obs, dom)
    view = _competing(H, K, dom)
    info = {"applies": view is not None, "competitors": 0, "queries": 0}
    if view is None:
        return H, info
    t, vecs, ys, need, mk = view
    comps = []
    for c in _relate(vecs, ys, need):
        if repr(c) != repr(t):
            comps.append(c)
            if len(comps) >= max_comp:
                break
    info["competitors"] = len(comps)
    if not comps:
        return H, info
    alive = [(t, mk(t))]
    for c in comps:                                           # competitors that also reproduce every observation
        f = mk(c)
        if all(f(x) == y for x, y in K.items()):
            alive.append((c, f))
    info["consistent"] = len(alive) - 1
    pool = [x for x in _low(dom, 64) + list(larger(dom, list(K), 32)) if x not in K]
    while True:
        split = None
        for x in pool:
            vals = {repr(f(x)) for _, f in alive}
            if len(vals) > 1:
                split = x; break
        if split is None:
            break
        if info["queries"] >= max_q:
            info["outcome"] = "abstain: undecided"; return None, info
        y = obs.y(split)
        if y is None:
            info["outcome"] = "abstain: no query left"; return None, info
        info["queries"] += 1
        pool.remove(split)
        alive = [(c, f) for c, f in alive if f(split) == y]
        if not alive:
            info["outcome"] = "abstain: all refuted"; return None, info
    c = alive[0][0]
    if repr(c) == repr(t):
        info["outcome"] = "kept"; return H, info
    info["outcome"] = "switched"
    key = "t" if H.get("form") == "C1" else "h"
    return dict(H, **{key: X._r(c)}), info
