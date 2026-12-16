"""AR15 P0-A (contract results/L3/L3_AR15_CONTRACT.md): autonomous derivation of construction rules.

Given in advance (human): the schema language  forall a,b. F(g(a,b)) = g'(pi(F a, F b)), pi in {id, swap}; the generic
instantiation rule (use the equation at a = h x, b = t x and substitute x = g(h x, t x)); two generic unknown solvers
(enumeration, placeholder alignment); task generators. NOT given: which schemas hold (observed on source laws found by the
system), the cross-domain map (AR13 true-property score), the decomposition (h, t) and the base points (observed on the
target), the number of generators, hom vs antihom, and when to construct (consistency + probe agreement).
The construction code below has no branch on domain, operation or schema kind: schemas, decompositions and base points
are data. Usage: python3 l3ar15_construct.py [--quick]"""
import itertools, json, os, random, sys, time
import loop2, loop3
import l3s5_axiom as X
import l3ar12_roles as R, l3ar13_axioms as A13
import l3ar14_generative as G14

sys.setrecursionlimit(20000)
SYM = (0, 1, 2, 3)
OUT = "results/L3/ar15/A"
TASK_CPU = 20.0
PFX = "AR15-A"        # task / fit / hidden / probe seed prefix ("AR15-A2" = fresh tasks for the r2 check)
R2 = False            # AR15 A r2 (design change 1): unreached unknowns are never fixed by a length-0 choice


def safe(t, x):
    return loop2.safe(t, x, [])


def ap(f, *a):
    try:
        return f(*a)
    except Exception:
        return None


# ------------------------------------------------------------------ domain samplers (inputs only; no laws)
def sampler(dom, r):
    if dom == "nat":
        return lambda: r.randrange(0, 301)
    if dom == "list":
        return lambda: tuple(r.choice(SYM) for _ in range(r.randrange(1, 10)))
    if dom == "rel":
        U = loop2.DOM["universe"]
        return lambda: r.choice(U)
    raise KeyError(dom)


def pair_sampler(dom, r):
    """pairs on which the binary operations are defined (same carrier size for rel)"""
    s = sampler(dom, r)
    if dom != "rel":
        return lambda: (s(), s())
    by = {}
    for v in loop2.DOM["universe"]:
        by.setdefault(v[0], []).append(v)
    ns = [n for n in by if len(by[n]) > 1]
    return lambda: (lambda n: (r.choice(by[n]), r.choice(by[n])))(r.choice(ns))


# ------------------------------------------------------------------ 1. schemas observed on source laws
def observe_schemas(dom, laws, seed):
    """per law, every (g, g', pi) holding on 200 sampled pairs (>= 100 defined): OBSERVED; returns {schema: n_laws}"""
    loop3.set_dom(dom)
    B = loop2.BINARY
    r = random.Random(seed)
    ps = pair_sampler(dom, r)
    pairs = [ps() for _ in range(200)]
    out = {}
    for t in laws:
        F = lambda x, t=t: safe(t, x)
        Fv = {}
        for a, b in pairs:
            for v in (a, b):
                if v not in Fv:
                    Fv[v] = F(v)
        for g, g2 in itertools.product(B, B):
            lhs = []
            for a, b in pairs:
                ab = ap(B[g], a, b)
                lhs.append(None if ab is None else F(ab))
            for pi in (0, 1):
                n, ok = 0, True
                for (a, b), l in zip(pairs, lhs):
                    fa, fb = Fv[a], Fv[b]
                    if l is None or fa is None or fb is None:
                        continue
                    rr = ap(B[g2], *((fa, fb) if pi == 0 else (fb, fa)))
                    if rr is None:
                        continue
                    n += 1
                    if rr != l:
                        ok = False; break
                if ok and n >= 100:
                    out[(g, g2, pi)] = out.get((g, g2, pi), 0) + 1
    return out


def first_l2(fit, k):
    return G14.first_l2(fit, k)


def source_laws(dom):
    """laws the system finds by L2 search on source tasks (the source generator is the only human input)"""
    loop3.set_dom(dom); X.STREAMS = X.LISTS = None
    laws = []
    if dom == "nat":
        r = random.Random("AR15-A-nat-source")
        for c in (2, 3, 4, 5, 6):
            xs = sorted(r.sample(range(0, 60), 16))
            t = first_l2([(x, c * x) for x in xs], 4)
            if t is not None:
                laws.append(t)
    else:
        r = random.Random("AR15-A-rel-source")
        U = loop2.DOM["universe"]
        tries = 0
        while len(laws) < 16 and tries < 400:
            tries += 1
            term = R.FAM.rand_term(r, ["x"], r.choice((1, 2, 3)), need="x")
            if term is None:
                continue
            xs = [r.choice(U) for _ in range(16)]
            ys = [safe(term, x) for x in xs]
            if any(y is None for y in ys):
                continue
            t = first_l2(list(zip(xs, ys)), 3)
            if t is not None and repr(t) not in map(repr, laws):
                laws.append(t)
    return laws


# ------------------------------------------------------------------ 2. target generative structure
def unary_terms(dom):
    loop3.set_dom(dom)
    U, B = list(loop2.UNARY), list(loop2.BINARY)
    T = ["x"] + [(u, "x") for u in U] + [(u, (u2, "x")) for u in U for u2 in U]
    T += [(b, "x", "x") for b in B] + [(b, "x", (u, "x")) for b in B for u in U] + [(b, (u, "x"), "x") for b in B for u in U]
    return T


def tsize(t):
    return 0 if isinstance(t, str) else 1 + sum(tsize(a) for a in t[1:])


def skeleton(x, h, t, memo, limit):
    """expand the decomposition below x; returns the set of base points reached or None if it does not terminate"""
    stack, seen, base = [x], set(), set()
    while stack:
        v = stack.pop()
        if v in seen:
            continue
        seen.add(v)
        if len(seen) > limit:
            return None
        if v in memo:
            kind = memo[v]
        else:
            a, b = safe(h, v), safe(t, v)
            kind = memo[v] = ("base",) if (a is None or b is None or a == v or b == v) else ("node", a, b)
        if kind[0] == "base":
            base.add(v)
        else:
            stack += [kind[1], kind[2]]
    return base


def decompositions(dom, g, seed="AR15-A-decomp"):
    """first (h, t) by size with g(h x, t x) = x wherever both are defined, productive on >= half the samples, every
    expansion terminating and at most 16 distinct base points over 200 samples (all OBSERVED)"""
    loop3.set_dom(dom)
    G = loop2.BINARY[g]
    r = random.Random(seed + "/" + dom)
    s = sampler(dom, r)
    xs = [s() for _ in range(200)]
    T = sorted(unary_terms(dom), key=tsize)
    vals = {}
    for h in T:
        vals[repr(h)] = [safe(h, x) for x in xs]
    pairs = sorted(((h, t) for h in T for t in T), key=lambda p: tsize(p[0]) + tsize(p[1]))
    for h, t in pairs:
        vh, vt = vals[repr(h)], vals[repr(t)]
        ok, prod = True, 0
        for i, x in enumerate(xs):
            a, b = vh[i], vt[i]
            if a is None or b is None:
                continue
            if ap(G, a, b) != x:
                ok = False; break
            prod += a != x and b != x
        if not ok or prod < 100:
            continue
        memo, base = {}, set()
        for x in xs:
            bs = skeleton(x, h, t, memo, 5000)
            if bs is None:
                ok = False; break
            base |= bs
            if len(base) > 16:
                ok = False; break
        if ok:
            return {"h": h, "t": t, "base": sorted(base, key=repr), "status": "OBSERVED"}
    return None


# ------------------------------------------------------------------ 3. construction and unknowns
class Construction:
    """F(x) = A[x] at base points, else g'(pi(F(h x), F(t x))): the instantiated schema under the decomposition"""

    def __init__(self, dom, schema, dec):
        self.dom, (self.g, self.g2, self.pi), self.h, self.t = dom, schema, dec["h"], dec["t"]
        self.memo = {}

    def expand(self, x):
        k = self.memo.get(x)
        if k is None:
            a, b = safe(self.h, x), safe(self.t, x)
            k = self.memo[x] = ("base",) if (a is None or b is None or a == x or b == x) else ("node", a, b)
        return k

    def base_of(self, x):
        return skeleton(x, self.h, self.t, self.memo, 5000)

    def value(self, x, A, op):
        """op: the binary operation applied at nodes (the real g' or a placeholder-aware one)"""
        order, st, seen = [], [(x, False)], set()
        while st:                                      # iterative post-order: children before parents
            v, done = st.pop()
            if done:
                order.append(v); continue
            if v in seen:
                continue
            seen.add(v)
            st.append((v, True))
            k = self.expand(v)
            if k[0] == "node":
                st += [(k[1], False), (k[2], False)]
        val = {}
        for v in order:
            k = self.expand(v)
            if k[0] == "base":
                val[v] = A.get(v)
            else:
                fa, fb = val.get(k[1]), val.get(k[2])
                if fa is None or fb is None:
                    val[v] = None
                else:
                    val[v] = ap(op, *((fa, fb) if self.pi == 0 else (fb, fa)))
            if len(val) > 20000:
                return None
        return val.get(x)


def parametric(dom, g2, seed="AR15-A-param"):
    """g' commutes with renaming the elements of tuple values (OBSERVED on 200 pairs); False for non-tuple values"""
    loop3.set_dom(dom)
    G = loop2.BINARY[g2]
    r = random.Random(seed)
    ps = pair_sampler(dom, r)
    n = 0
    for _ in range(200):
        a, b = ps()
        if not isinstance(a, tuple) or (a and not all(isinstance(v, int) for v in a)):
            return False
        phi = {s: ("q", r.random()) for s in set(a) | set(b)}
        m = lambda v: tuple(phi[e] for e in v)
        lhs, rhs = ap(G, m(a), m(b)), ap(G, a, b)
        if rhs is None:
            continue
        n += 1
        if lhs != m(rhs):
            return False
    return n >= 100


def closure_constraints(C, base):
    """base points b3 = g(b1, b2): the schema itself constrains the unknowns (F(b3) = g'(pi(F b1, F b2)))"""
    G = loop2.BINARY[C.g]
    out = []
    for b1 in base:
        for b2 in base:
            b3 = ap(G, b1, b2)
            if b3 is not None and b3 in base:
                out.append((b1, b2, b3))
    return out


def solve_placeholders(C, fit, base, maxlen=4, limit=3):
    """tuple values, parametric g': each unknown is a word of placeholders; lengths enumerated, contents aligned"""
    G2 = loop2.BINARY[C.g2]
    cons = closure_constraints(C, base)
    sols = []
    if R2:                                             # r2 fix: an unknown no fit input reaches is open (any length)
        reached = set()
        for x, _ in fit:
            reached |= C.base_of(x) or set()
        base = [b for b in base if b in reached]
    if len(base) > 6:
        return sols
    for L in itertools.product(range(maxlen + 1), repeat=len(base)):
        A = {b: tuple(("p", i, j) for j in range(n)) for i, (b, n) in enumerate(zip(base, L))}
        val, ok = {}, True
        for x, y in fit:
            s = C.value(x, A, G2)
            if s is None or y is None or not isinstance(y, tuple) or len(s) != len(y):
                ok = False; break
            for p, v in zip(s, y):
                if val.setdefault(p, v) != v:
                    ok = False; break
            if not ok:
                break
        if not ok:
            continue
        Av = {b: tuple(val.get(p) for p in w) for b, w in A.items()}
        if any(v is None for w in Av.values() for v in w):
            Av = {b: w for b, w in Av.items() if all(v is not None for v in w)}   # undetermined unknowns stay open
        if any(b1 in Av and b2 in Av and b3 in Av and ap(G2, *((Av[b1], Av[b2]) if C.pi == 0 else (Av[b2], Av[b1]))) != Av[b3]
               for b1, b2, b3 in cons):
            continue
        sols.append(Av)
        if len(sols) >= limit:
            break
    return sols


def solve_enum(C, fit, base, deadline, limit=3):
    """any value type: backtracking over candidate values 0..max output (ints) for each unknown; constraints are fit
    points and closure constraints, checked as soon as their unknowns are assigned"""
    G2 = loop2.BINARY[C.g2]
    ys = [y for _, y in fit]
    if not all(isinstance(y, int) for y in ys):
        return []
    cand = range(0, max(ys) + 1)
    cons = []
    for x, y in fit:
        bs = C.base_of(x)
        if bs is None:
            return []
        cons.append((frozenset(bs), "fit", x, y))
    for b1, b2, b3 in closure_constraints(C, base):
        cons.append((frozenset((b1, b2, b3)), "cl", (b1, b2), b3))
    order = sorted(base, key=lambda b: -sum(b in c[0] for c in cons))
    cons.sort(key=lambda c: (len(c[0]), repr(c[2])))
    sols = []

    def check(A, assigned):
        for bs, kind, a, y in cons:
            if not bs <= assigned:
                continue
            if kind == "fit":
                if C.value(a, A, G2) != y:
                    return False
            else:
                b1, b2 = a
                if ap(G2, *((A[b1], A[b2]) if C.pi == 0 else (A[b2], A[b1]))) != A[y]:
                    return False
        return True

    def rec(i, A, assigned):
        if len(sols) >= limit or time.process_time() > deadline:
            return
        if i == len(order):
            sols.append(dict(A)); return
        b = order[i]
        if not any(b in c[0] for c in cons):
            return                                     # an unconstrained unknown: no unique construction
        for v in cand:
            A[b] = v
            if check(A, assigned | {b}):
                rec(i + 1, A, assigned | {b})
            if len(sols) >= limit or time.process_time() > deadline:
                break
        A.pop(b, None)

    rec(0, {}, frozenset())
    return sols


# ------------------------------------------------------------------ 4. use rule: consistent, complete, agreeing
def construct(dom, schemas, fit, probes, deccache, paramcache, deadline):
    """returns (function, info) or (None, reason). Same code for every domain, schema and generator count."""
    loop3.set_dom(dom)
    cands, tried = [], 0
    for sc in schemas:
        g, g2, pi = sc
        if g not in loop2.BINARY or g2 not in loop2.BINARY:
            continue
        if g not in deccache:
            deccache[g] = decompositions(dom, g)
        dec = deccache[g]
        if dec is None:
            continue
        tried += 1
        C = Construction(dom, sc, dec)
        base = set(dec["base"])                       # base points reached by the inputs at hand too (e.g. an identity)
        for x in [x for x, _ in fit] + list(probes):
            bs = C.base_of(x)
            if bs is None:
                base = None; break
            base |= bs
        if base is None or len(base) > 16:
            continue
        base = sorted(base, key=repr)
        if g2 not in paramcache:
            paramcache[g2] = parametric(dom, g2)
        sols = solve_placeholders(C, fit, base) if paramcache[g2] else solve_enum(C, fit, base, deadline)
        for A in sols:
            f = (lambda x, C=C, A=A: C.value(x, A, loop2.BINARY[C.g2]))
            pv = [f(p) for p in probes]
            if any(v is None for v in pv):
                continue                               # incomplete: a base value the fit data leave open
            cands.append((f, sc, dec, A, tuple(pv)))
        if time.process_time() > deadline:
            return None, {"why": "deadline", "tried": tried}
    if not cands:
        return None, {"why": "no consistent complete construction", "tried": tried}
    if len({c[4] for c in cands}) > 1:
        return None, {"why": "constructions disagree on probes", "tried": tried, "n": len(cands)}
    f, sc, dec, A, _ = cands[0]
    return f, {"why": "constructed", "tried": tried, "n": len(cands), "schema": list(sc), "h": repr(dec["h"]),
               "t": repr(dec["t"]), "base_points": len(A), "base": [repr(b) for b in sorted(A, key=repr)][:16],
               "status": {"schema_source": "OBSERVED", "decomposition": "OBSERVED", "termination": "OBSERVED",
                          "target_schema": "UNKNOWN (assumed; fit-consistent OBSERVED)",
                          "construction": "PROVEN given the premises (well-founded induction)"}}


# ------------------------------------------------------------------ tasks
def tasks_for(dom, r):
    loop3.set_dom(dom)
    out = []
    if dom == "nat":
        for _ in range(16):
            c = r.randrange(2, 61)
            out.append({"kind": "NAT-HOM", "f": (lambda c: (lambda x: c * x))(c), "desc": f"{c}*x"})
        tries = 0
        while sum(t["kind"] == "NAT-NON" for t in out) < 16 and tries < 3000:
            tries += 1
            term = R.FAM.rand_term(r, ["x"], r.choice((1, 2, 3)), need="x")
            if term is None:
                continue
            f = (lambda term: (lambda x: safe(term, x)))(term)
            if any(f(x) is None or f(x) > 10 ** 6 for x in range(0, 301, 7)):
                continue
            prs = [(r.randrange(0, 150), r.randrange(0, 150)) for _ in range(40)]
            if all(f(a + b) == f(a) + f(b) for a, b in prs):
                continue
            out.append({"kind": "NAT-NON", "f": f, "desc": repr(term)})
    else:
        for kind in ("LIST-HOM", "LIST-ANTI"):
            for _ in range(16):
                G = {a: tuple(r.choice(SYM) for _ in range(r.randrange(1, 4))) for a in SYM}
                if kind == "LIST-HOM":
                    f = (lambda G: (lambda x: tuple(v for a in x for v in G[a])))(G)
                else:
                    f = (lambda G: (lambda x: tuple(v for a in reversed(x) for v in G[a])))(G)
                out.append({"kind": kind, "f": f, "desc": repr(G)})
        tries = 0
        while sum(t["kind"] == "LIST-NON" for t in out) < 16 and tries < 3000:
            tries += 1
            term = R.FAM.rand_term(r, ["x"], r.choice((2, 3, 4)), need="x")
            if term is None:
                continue
            f = (lambda term: (lambda x: safe(term, x)))(term)
            sx = [G14.rand_list(r, 1, 6) for _ in range(40)]; sy = [G14.rand_list(r, 1, 6) for _ in range(40)]
            vals = [(f(a + b), f(a), f(b)) for a, b in zip(sx, sy)]
            if any(v is None for w in vals for v in w):
                continue
            if all(ab == fa + fb for ab, fa, fb in vals) or all(ab == fb + fa for ab, fa, fb in vals):
                continue
            out.append({"kind": "LIST-NON", "f": f, "desc": repr(term)})
    return out


def inputs(dom, r, n):
    return [r.randrange(0, 301) for _ in range(n)] if dom == "nat" else [G14.rand_list(r, 1, 7) for _ in range(n)]


# ------------------------------------------------------------------ main
def main(quick=False, doms=("nat", "list"), summary_only=False):
    t00 = time.process_time()
    out = {"contract": "results/L3/L3_AR15_CONTRACT.md"}
    # 1. sources
    src = {}
    for d in ("nat", "rel"):
        t0 = time.process_time()
        laws = source_laws(d)
        sch = observe_schemas(d, laws, "AR15-A-schema/" + d)
        src[d] = {"laws": [repr(t) for t in laws], "schemas": {repr(k): v for k, v in sch.items()}, "raw": sch,
                  "cpu": round(time.process_time() - t0, 2)}
        print(d, "laws", len(laws), "schemas", len(sch), {k: v for k, v in sch.items()}, flush=True)
    out["sources"] = {d: {k: v for k, v in s.items() if k != "raw"} for d, s in src.items()}
    # 2. correspondences
    R.score = A13.pscore
    P = {d: R.properties(d)[0] for d in ("nat", "list", "rel")}
    L = {d: R.literals(P[d]) for d in P}
    ops = {}
    for d in P:
        loop3.set_dom(d); ops[d] = (list(loop2.UNARY), list(loop2.BINARY))
    maps = {}
    for s in ("nat", "rel"):
        for t in ("nat", "list"):
            maps[(s, t)] = {b: b for b in ops[s][1]} if s == t else R.best_map(L[s], L[t], *ops[s], *ops[t])[1]
    out["maps"] = {f"{s}->{t}": m for (s, t), m in maps.items()}

    def transfer(t, M):
        S = []
        for s in ("nat", "rel"):
            for (g, g2, pi) in src[s]["raw"]:
                m = M[(s, t)]
                if g in m and g2 in m and (m[g], m[g2], pi) not in S:
                    S.append((m[g], m[g2], pi))
        return S

    rows = []
    rM = random.Random("AR15-A-rand")
    os.makedirs(OUT, exist_ok=True)
    for dom in ("nat", "list"):
        ck = os.path.join(OUT, f"rows_{dom}{'_quick' if quick else ''}{'_r2' if R2 else ''}{'_fresh' if PFX != 'AR15-A' else ''}.jsonl")   # restart support
        done = {}
        if os.path.exists(ck):
            for line in open(ck):
                x = json.loads(line); done[(x["amb"], x["i"])] = x

        loop3.set_dom(dom); X.STREAMS = X.LISTS = None
        auto_s = transfer(dom, maps)
        tonly_s = [(g, g2, pi) for g in ops[dom][1] for g2 in ops[dom][1] for pi in (0, 1)]
        rand_maps = []
        for _ in range(8):
            M = {}
            for s in ("nat", "rel"):
                M[(s, dom)] = {b: rM.choice(ops[dom][1]) for b in ops[s][1]}
            rand_maps.append(transfer(dom, M))
        out.setdefault("schemas_used", {})[dom] = {"AUTO": [list(s) for s in auto_s], "TONLY_n": len(tonly_s),
                                                    "RAND": [[list(s) for s in m] for m in rand_maps]}
        print(dom, "AUTO schemas", auto_s, flush=True)
        if summary_only or dom not in doms:            # the random-map stream above stays aligned across runs
            rows += sorted(done.values(), key=lambda x: (x["amb"] != "low", x["i"]))
            continue
        deccache, paramcache = {}, {}
        rp = random.Random(PFX + "-probe/" + dom)
        probes = inputs(dom, rp, 200)
        r = random.Random(PFX + "/" + dom)
        T = tasks_for(dom, r)
        if quick:
            T = [t for k in ("NAT-HOM", "NAT-NON", "LIST-HOM", "LIST-ANTI", "LIST-NON") for t in T if t["kind"] == k][:0] or \
                [t for t in T][:: 8]
        hidden = inputs(dom, random.Random(PFX + "-hidden/" + dom), 40)
        loop3.set_dom(dom)
        for amb, nfit in (("low", 16), ("high", 3)):
            for i, Tk in enumerate(T):
                if (amb, i) in done:
                    rows.append(done[(amb, i)]); continue
                rr = random.Random(f"{PFX}-fit/{dom}/{amb}/{i}")
                fit = [(x, Tk["f"](x)) for x in inputs(dom, rr, nfit)]
                if any(y is None for _, y in fit):
                    continue
                hy = [Tk["f"](x) for x in hidden]
                good = lambda F: F is not None and all(F(x) == y for x, y in zip(hidden, hy))
                row = {"dom": dom, "kind": Tk["kind"], "amb": amb, "i": i, "task": Tk["desc"][:80]}
                t0 = time.process_time(); n4 = first_l2(fit, 4); c4 = time.process_time() - t0
                fn = (lambda t: (lambda x: safe(t, x))) (n4) if n4 is not None else None
                nok = {"correct": good(fn), "answered": n4 is not None, "cpu": round(c4, 3)}
                row["NOK"] = nok
                row["SRC0"] = dict(nok, constructed=False)            # no source schema: the machinery has nothing to use

                def arm(schemas):
                    t0 = time.process_time()
                    F, info = construct(dom, schemas, fit, probes, deccache, paramcache, t0 + TASK_CPU)
                    c = time.process_time() - t0
                    if F is not None:
                        return {"correct": good(F), "answered": True, "constructed": True, "info": info, "cpu": round(c, 3)}
                    return {"correct": nok["correct"], "answered": nok["answered"], "constructed": False, "info": info,
                            "cpu": round(c + c4, 3)}
                row["AUTO"] = arm(auto_s)
                row["TONLY"] = arm(tonly_s)
                # HUMAN: the AR14 rule (free-monoid hom, singleton generators), applicable only where its code applies
                t0 = time.process_time()
                Fh, why = None, "not applicable"
                if dom == "list":
                    g = maps[("nat", "list")].get("add")
                    d14 = G14.decomposition(g) if g else None
                    if d14:
                        sols = G14.solve_G(fit, g, *d14)
                        if len(sols) == 1 and set(sols[0]) == set(SYM) and all(v is not None for w in sols[0].values() for v in w):
                            G = sols[0]
                            Fh = (lambda x, G=G, g=g, d=d14: G14.F_sym(x, g, d[0], d[1], G))
                            why = "constructed"
                        else:
                            why = f"alignment solutions {len(sols)}"
                ch = time.process_time() - t0
                row["HUMAN"] = ({"correct": good(Fh), "answered": True, "constructed": True, "why": why, "cpu": round(ch, 3)}
                                if Fh else {"correct": nok["correct"], "answered": nok["answered"], "constructed": False,
                                            "why": why, "cpu": round(ch + c4, 3)})
                rc = rw = rk = 0
                for S in rand_maps:
                    a = arm(S)
                    rc += a["correct"]; rw += a["answered"] and not a["correct"]; rk += a["constructed"] and not a["correct"]
                row["RAND"] = {"correct": rc / 8, "wrong": rw / 8, "constructed_wrong": rk / 8}
                rows.append(row)
                with open(ck, "a") as fh:
                    fh.write(json.dumps(row, default=str) + "\n")
                print(dom, amb, Tk["kind"].ljust(9), "NOK", int(nok["correct"]), "AUTO", int(row["AUTO"]["correct"]),
                      row["AUTO"]["info"]["why"][:22], "TONLY", int(row["TONLY"]["correct"]), "HUMAN", int(row["HUMAN"]["correct"]),
                      "RAND", row["RAND"]["correct"], flush=True)
    summ = {}
    for kind in ("NAT-HOM", "NAT-NON", "LIST-HOM", "LIST-ANTI", "LIST-NON"):
        for amb in ("low", "high"):
            S = [x for x in rows if x["kind"] == kind and x["amb"] == amb]
            d = {"n": len(S)}
            for a in ("NOK", "SRC0", "AUTO", "TONLY", "HUMAN"):
                d[a] = {"correct": sum(x[a]["correct"] for x in S),
                        "wrong": sum(1 for x in S if x[a]["answered"] and not x[a]["correct"]),
                        "constructed": sum(x[a].get("constructed", False) for x in S),
                        "constructed_wrong": sum(1 for x in S if x[a].get("constructed") and not x[a]["correct"]),
                        "cpu": round(sum(x[a]["cpu"] for x in S), 2)}
            d["RAND"] = {k: round(sum(x["RAND"][k] for x in S), 3) for k in ("correct", "wrong", "constructed_wrong")}
            d["AUTO"]["base_points"] = sorted({x["AUTO"]["info"].get("base_points") for x in S if x["AUTO"]["constructed"]})
            summ[f"{kind}/{amb}"] = d
    out["rows"] = rows; out["summary"] = summ; out["cpu"] = round(time.process_time() - t00, 1)
    os.makedirs(OUT, exist_ok=True)
    name = ("construct_quick" if quick else "construct") + ("_r2" if R2 else "") + ("_fresh" if PFX != "AR15-A" else "") + ".json"
    json.dump(out, open(os.path.join(OUT, name), "w"), indent=1, default=str)
    print(json.dumps(summ, indent=1, default=str))


if __name__ == "__main__":
    a = sys.argv[1:]
    doms = tuple(d for d in ("nat", "list") if d in a) or ("nat", "list")
    R2 = "--r2" in a
    PFX = "AR15-A2" if "--fresh" in a else "AR15-A"
    main(quick="--quick" in a, doms=doms, summary_only="--summary" in a)
