"""Structural construction (AR21; contract results/L3/L3_AR21_CONTRACT.md).

One domain-independent module: the representation of a binary operation g is chosen from observed algebra
(ordered decomposition by small terms; else a semilattice with finitely many join-irreducibles over the domain's
enumerable universe -> set representation; else none). A target F satisfying F(g(a,b)) = c(pi(F a, F b)) is
constructed from its values at base points (observed), accepted only after prediction checks, and emitted as a pure-data
spec {"form": "STRUCT", ...} that l3s7_axiom.predictor executes. Structure knowledge (decompositions, lattices,
automorphisms) is computed once per domain and can be carried between sessions as a library entry {"form": "STRUCTURE"}."""
import random, time
import loop2, loop3
import l3_learn as L, l3s15_axiom as C15

SHARE = True
CACHE = {}
KNOWN = {}      # AR29: structure knowledge registered for the session; every path that needs the structure loads it
STATS = {"aut_computations": 0, "aut_cpu": 0.0, "structure_cpu": 0.0, "structure_computed": 0, "structure_loaded": 0}
MAXBASE, MAXJI, NCHECK = 16, 64, 2


def ap(f, *a):
    try:
        return f(*a)
    except Exception:
        return None


def safe(t, x):
    return loop2.safe(t, x, [])


def tup(v):
    return tuple(tup(a) for a in v) if isinstance(v, list) else v


def samples(dom):
    loop3.set_dom(dom)
    return list(dict.fromkeys(list(L.af_inputs(dom)) + list(C15.low(dom))))


# ------------------------------------------------------------------ ordered decomposition (AR15)
def unary_terms():
    U, B = list(loop2.UNARY), list(loop2.BINARY)
    T = ["x"] + [(u, "x") for u in U] + [(u, (u2, "x")) for u in U for u2 in U]
    T += [(b, "x", "x") for b in B] + [(b, "x", (u, "x")) for b in B for u in U] + [(b, (u, "x"), "x") for b in B for u in U]
    return T


def tsize(t):
    return 0 if isinstance(t, str) else 1 + sum(tsize(a) for a in t[1:])


def expand(h, t, x, memo):
    k = memo.get(x)
    if k is None:
        a, b = safe(h, x), safe(t, x)
        k = memo[x] = ("base",) if (a is None or b is None or a == x or b == x) else ("node", a, b)
    return k


def base_of(h, t, x, memo, limit=5000):
    stack, seen, base = [x], set(), set()
    while stack:
        v = stack.pop()
        if v in seen:
            continue
        seen.add(v)
        if len(seen) > limit:
            return None
        k = expand(h, t, v, memo)
        if k[0] == "base":
            base.add(v)
        else:
            stack += [k[1], k[2]]
    return base


def decomposition(dom, g, xs):
    G = loop2.BINARY[g]
    T = sorted(unary_terms(), key=tsize)
    vals = {repr(h): [safe(h, x) for x in xs] for h in T}
    for h, t in sorted(((h, t) for h in T for t in T), key=lambda p: tsize(p[0]) + tsize(p[1])):
        vh, vt = vals[repr(h)], vals[repr(t)]
        ok, prod = True, 0
        for i, x in enumerate(xs):
            a, b = vh[i], vt[i]
            if a is None or b is None:
                continue
            if ap(G, a, b) != x:
                ok = False; break
            prod += a != x and b != x
        if not ok or prod < len(xs) // 2:
            continue
        memo, base = {}, set()
        for x in xs:
            bs = base_of(h, t, x, memo)
            if bs is None:
                ok = False; break
            base |= bs
            if len(base) > MAXBASE:
                ok = False; break
        if ok:
            return {"h": h, "t": t, "base": sorted(base, key=repr)}
    return None


# ------------------------------------------------------------------ semilattice, lattice, automorphisms (AR20, AR19)
def semilattice(f, xs, n=300):
    r = random.Random("AR21-semi")
    k = 0
    for _ in range(n * 3):
        a, b, c = r.choice(xs), r.choice(xs), r.choice(xs)
        ab = ap(f, a, b)
        if ab is None:
            continue
        k += 1
        if ap(f, a, a) != a or ap(f, b, a) != ab:
            return False
        bc = ap(f, b, c)
        if bc is not None and ap(f, ab, c) != ap(f, a, bc):
            return False
        if k >= n:
            break
    return k >= 50


def lattice(f, V):
    leq = lambda a, b: ap(f, a, b) == b
    JI, mins = [], []
    for x in V:
        below = [a for a in V if a != x and leq(a, x)]
        if not below:
            mins.append(x); continue
        j = below[0]
        for a in below[1:]:
            j = ap(f, j, a)
        if j != x:
            JI.append(x)
    return JI, mins


def automorphisms(V, U, B, limit=2000):
    n = len(V)
    idx = {v: i for i, v in enumerate(V)}
    tu = {u: [idx.get(ap(f, v), -1) for v in V] for u, f in U.items()}
    tb = {b: [[idx.get(ap(f, v, w), -1) for w in V] for v in V] for b, f in B.items()}
    col = [0] * n
    for _ in range(4):
        new = []
        for i in range(n):
            sig = [col[i]]
            for t in tu.values():
                j = t[i]; sig.append((-1 if j < 0 else col[j], j == i))
            for t in tb.values():
                row = sorted(__import__("collections").Counter((col[j], -1 if t[i][j] < 0 else col[t[i][j]]) for j in range(n)).items())
                sig.append((t[i][i] == i, tuple(row)))
            new.append(repr(sig))
        m = {s: k for k, s in enumerate(sorted(set(new)))}
        col2 = [m[s] for s in new]
        stop = len(set(col2)) == len(set(col))
        col = col2
        if stop:
            break
    sols = []

    def prop(phi, inv, i, j):
        st = [(i, j)]
        while st:
            a, b = st.pop()
            if phi[a] != -1:
                if phi[a] != b:
                    return False
                continue
            if inv[b] != -1 or col[a] != col[b]:
                return False
            phi[a] = b; inv[b] = a
            for t in tu.values():
                x, y = t[a], t[b]
                if (x < 0) != (y < 0):
                    return False
                if x >= 0:
                    st.append((x, y))
            for t in tb.values():
                for k in range(n):
                    pk = phi[k]
                    if pk == -1:
                        continue
                    for x, y in ((t[a][k], t[b][pk]), (t[k][a], t[pk][b])):
                        if (x < 0) != (y < 0):
                            return False
                        if x >= 0:
                            st.append((x, y))
        return True

    def rec(phi, inv):
        if len(sols) >= limit:
            return
        free = [i for i in range(n) if phi[i] == -1]
        if not free:
            sols.append(phi); return
        i = min(free, key=lambda i: sum(1 for j in range(n) if inv[j] == -1 and col[j] == col[i]))
        for j in range(n):
            if inv[j] == -1 and col[j] == col[i]:
                p2, i2 = list(phi), list(inv)
                if prop(p2, i2, i, j):
                    rec(p2, i2)
    rec([-1] * n, [-1] * n)
    return sols


# ------------------------------------------------------------------ structure knowledge (computed once, shareable)
def structure(dom, known=None):
    """{"dom", "ops": {g: rep}, "V": universe or None}; from a library STRUCTURE entry when given"""
    if dom in CACHE:
        return CACHE[dom]
    if known is None:
        known = KNOWN.get(dom)
    if known is not None:
        S = {"dom": dom, "ops": known["ops"], "V": [tup(v) for v in known["V"]] if known.get("V") else None,
             "aut": known.get("aut")}
        for g, o in S["ops"].items():
            for k in ("basepts", "JI", "mins"):
                if k in o:
                    o[k] = [tup(b) for b in o[k]]
            for k in ("h", "t"):
                if k in o:
                    o[k] = tup(o[k])
        CACHE[dom] = S; STATS["structure_loaded"] += 1
        return S
    t0 = time.process_time()
    loop3.set_dom(dom)
    xs = samples(dom)
    V = list(loop2.DOM.get("universe") or []) or None
    ops = {}
    for g, f in list(loop2.BINARY.items()):
        d = decomposition(dom, g, xs[:200])
        if d is not None:
            ops[g] = {"rep": "ordered", "h": d["h"], "t": d["t"], "basepts": d["base"]}
            continue
        if V is not None and semilattice(f, V):
            JI, mins = lattice(f, V)
            if len(JI) <= MAXJI:
                ops[g] = {"rep": "set", "JI": JI, "mins": mins}
                continue
        ops[g] = {"rep": "none"}
    Vset = set(V or [])
    for g, o in ops.items():                         # AR22: observed coverage of each representation's domain
        if o["rep"] == "ordered":
            memo = {}
            o["coverage"] = round(sum(base_of(o["h"], o["t"], x, memo) is not None for x in xs) / max(1, len(xs)), 4)
        elif o["rep"] == "set":
            o["coverage"] = round(sum(x in Vset for x in xs) / max(1, len(xs)), 4)
    S = {"dom": dom, "ops": ops, "V": V, "aut": None}
    CACHE[dom] = S
    STATS["structure_cpu"] += time.process_time() - t0; STATS["structure_computed"] += 1
    return S


def get_aut(S):
    """automorphisms of the domain's operation language on its universe: computed once and shared (SHARE)"""
    if SHARE and S.get("aut") is not None:
        return S["aut"]
    t0 = time.process_time()
    loop3.set_dom(S["dom"])
    aut = automorphisms(S["V"], dict(loop2.UNARY), dict(loop2.BINARY))
    STATS["aut_computations"] += 1; STATS["aut_cpu"] += time.process_time() - t0
    if SHARE:
        S["aut"] = aut
    return aut


def export(dom):
    S = CACHE[dom]
    return {"form": "STRUCTURE", "dom": dom, "ops": S["ops"], "V": S["V"], "aut": S.get("aut")}


# ------------------------------------------------------------------ executable specs
def predictor(spec):
    if spec["form"] == "STRUCTURE":
        return lambda x: None
    dom = spec["dom"]
    loop3.set_dom(dom)
    S = structure(dom)
    comb = loop2.BINARY[spec["comb"]]
    A = {tup(k): tup(v) for k, v in spec["A"]}
    pi = spec.get("pi", 0)
    if spec["rep"] == "ordered":
        h, t = tup(spec["h"]), tup(spec["t"])
        memo = {}

        def F(x):
            x = tup(x)
            order, st, seen = [], [(x, False)], set()
            while st:
                v, done = st.pop()
                if done:
                    order.append(v); continue
                if v in seen:
                    continue
                seen.add(v)
                if len(seen) > 20000:
                    return None
                st.append((v, True))
                k = expand(h, t, v, memo)
                if k[0] == "node":
                    st += [(k[1], False), (k[2], False)]
            val = {}
            for v in order:
                k = expand(h, t, v, memo)
                if k[0] == "base":
                    val[v] = A.get(v)
                else:
                    a, b = val.get(k[1]), val.get(k[2])
                    val[v] = None if a is None or b is None else ap(comb, *((a, b) if pi == 0 else (b, a)))
            return val.get(x)
        return F
    o = S["ops"][spec["g"]]
    g = loop2.BINARY[spec["g"]]
    Vset = set(S["V"] or [])
    parts = list(o["JI"]) + list(o["mins"])

    def F(x):
        x = tup(x)
        if x not in Vset:
            return None                              # outside the representation's scope (enumerable universe)
        vals = [A.get(j) for j in parts if ap(g, j, x) == x]
        if not vals or any(v is None for v in vals):
            return None
        acc = vals[0]
        for v in vals[1:]:
            acc = ap(comb, acc, v)
            if acc is None:
                return None
        return acc
    return F


def _spec(dom, rep, g, comb, pi, A, o):
    sp = {"form": "STRUCT", "rep": rep, "dom": dom, "g": g, "comb": comb, "pi": pi, "A": [[k, v] for k, v in A.items()]}
    if rep == "ordered":
        sp["h"], sp["t"] = o["h"], o["t"]
    return sp


# ------------------------------------------------------------------ construction
def in_scope(spec, x):
    """AR22: the representation's executable domain (where the spec answers; elsewhere it abstains)"""
    x = tup(x)
    S = structure(spec["dom"])
    if spec["rep"] == "ordered":
        return base_of(tup(spec["h"]), tup(spec["t"]), x, {}) is not None
    return x in set(S["V"] or [])


def applicability(dom, evidence, known=None):
    """AR23: zero-query evidence per representation from free premise instances (a, b, g(a,b)) already observed:
    'refuted' (no combiner consistent: proof), 'supported' (some combiner consistent), 'none' (no instance)"""
    S = structure(dom, known)
    loop3.set_dom(dom)
    obs = {}
    for x, y in evidence:
        obs[tup(x)] = tup(y)
    keys = [k for k in obs if obs[k] is not None]
    out = {}
    for g, o in S["ops"].items():
        if o["rep"] == "none":
            continue
        G = loop2.BINARY[g]
        inst = []
        for a in keys:
            for b in keys:
                z = ap(G, a, b)
                if z is not None and z in obs and z != a and z != b and obs[z] is not None:
                    inst.append((a, b, z))
            if len(inst) > 400:
                break
        if not inst:
            out[g] = {"status": "none", "instances": 0}; continue
        ok = []
        for c, f in loop2.BINARY.items():
            for pi in (0, 1):
                if all(ap(f, *((obs[a], obs[b]) if pi == 0 else (obs[b], obs[a]))) == obs[z] for a, b, z in inst):
                    ok.append([c, pi])
        out[g] = {"status": "supported" if ok else "refuted", "instances": len(inst), "consistent": ok[:4]}
    return out


def construct(dom, evidence, ask, check_ask, known=None, seed="AR21", want=None, only=None):
    """evidence: [(x, y)] observed so far; ask(x) -> value or None (denied / undefined) for base and distinguishing
    observations; check_ask for the acceptance checks. Returns (spec, info)."""
    S = structure(dom, known)
    loop3.set_dom(dom)
    obs = {tup(x): tup(y) for x, y in evidence}
    info = {"reps": {g: o["rep"] for g, o in S["ops"].items()}, "queries": 0, "tried": []}
    r = random.Random(seed + repr(sorted(map(repr, obs))[:3]))
    pool = samples(dom)

    def get(x, checker=False):
        if x in obs:
            return obs[x]
        v = (check_ask if checker else ask)(x)
        info["queries"] += 1
        if v is None:
            return None
        obs[x] = tup(v)
        return obs[x]
    groups = [(g, o) for g, o in S["ops"].items() if o["rep"] == "ordered"] + [(g, o) for g, o in S["ops"].items() if o["rep"] == "set"]
    if want == "full":                               # AR22: representations whose domain covers the domain's inputs
        groups = [(g, o) for g, o in groups if o.get("coverage", 0) >= 1.0]
    elif want == "partial":
        groups = [(g, o) for g, o in groups if o.get("coverage", 0) < 1.0]
    if only is not None:                             # AR23: representations allowed by the applicability evidence
        groups = [(g, o) for g, o in groups if g in only]
    info["want"] = want
    info["coverage"] = {g: o.get("coverage") for g, o in S["ops"].items() if o["rep"] != "none"}
    for g, o in groups:
        G = loop2.BINARY[g]
        if o["rep"] == "ordered":
            combs = [(c, pi) for c in loop2.BINARY for pi in (0, 1)]
            memo = {}
            base = set(o["basepts"])
            probes = [x for x in pool if base_of(o["h"], o["t"], x, memo) is not None][:200]
            for x in list(obs) + probes:
                bs = base_of(o["h"], o["t"], x, memo)
                if bs is not None:
                    base |= bs
            if len(base) > MAXBASE:
                info["tried"].append([g, "base too large"]); continue
            A = {}
            for b in sorted(base, key=repr):
                v = get(b)
                if v is None:
                    A = None; break
                A[b] = v
            if A is None:
                info["tried"].append([g, "base value unavailable"]); continue
            scope = lambda x, memo=memo, o=o: base_of(o["h"], o["t"], x, memo) is not None
        else:
            combs = [(c, 0) for c, f in loop2.BINARY.items() if semilattice(f, S["V"])]
            V = S["V"]; Vset = set(V)
            probes = random.Random("AR21-probes").sample(V, min(200, len(V)))
            aut = get_aut(S)
            idx = {v: i for i, v in enumerate(V)}
            base = list(o["JI"]) + list(o["mins"])
            group = list(aut)
            A, confirmed, refinements, fail = {}, 0, 0, False
            for _ in range(9):                               # orbit representatives, transfer, evidence-driven refinement
                A = {}
                seen_b = set()
                for b in base:
                    if b in seen_b:
                        continue
                    orb = {V[s[idx[b]]] for s in group}
                    seen_b |= orb
                    v = get(b)
                    if v is None or v not in idx:
                        fail = True; break
                    A[b] = v
                    for q in orb:
                        if q in obs:
                            A[q] = obs[q]; continue
                        imgs = {V[s[idx[v]]] for s in group if V[s[idx[b]]] == q}
                        if len(imgs) == 1:
                            A[q] = imgs.pop()
                        else:
                            w = get(q)
                            if w is None:
                                fail = True; break
                            A[q] = w
                    if fail:
                        break
                if fail:
                    break
                inferred = [q for q in base if q not in obs]
                bad = []
                for q in r.sample(inferred, min(2, len(inferred))):
                    w = get(q)
                    if w is None:
                        fail = True; break
                    if w != A[q]:
                        bad.append(q)
                    else:
                        confirmed += 1
                if fail or not bad:
                    break
                keep = []
                for s in group:
                    ok = True
                    for x, y in obs.items():
                        if x in idx and y in idx:
                            sx = V[s[idx[x]]]
                            if sx in obs and obs[sx] != V[s[idx[y]]]:
                                ok = False; break
                    if ok:
                        keep.append(s)
                group = keep or [list(range(len(V)))]
                refinements += 1
            if fail:
                info["tried"].append([g, "base value unavailable"]); continue
            info["symmetry"] = {"group": len(group), "refinements": refinements, "confirmed_instances": confirmed,
                                "unrefuted_transfers": sum(1 for q in base if q not in obs)}
            scope = lambda x, Vset=Vset: x in Vset
        alive = []
        for c, pi in combs:
            sp = _spec(dom, o["rep"], g, c, pi, A, o)
            f = predictor(sp)
            ins = [(x, y) for x, y in obs.items() if scope(x)]
            if all(f(x) == y for x, y in ins):
                alive.append((f, sp))
        while len(alive) > 1:
            pv = [tuple(a[0](p) for p in probes) for a in alive]
            if len(set(pv)) == 1:
                break
            i = next(j for j in range(len(probes)) if len({v[j] for v in pv}) > 1)
            w = get(probes[i])
            if w is None:
                alive = []; break
            alive = [a for a in alive if a[0](probes[i]) == w]
        if not alive:
            info["tried"].append([g, "no consistent combiner"]); continue
        f, sp = alive[0]
        if any(f(p) is None for p in probes):
            info["tried"].append([g, "incomplete"]); continue
        checks = [x for x in r.sample(pool, len(pool)) if scope(x) and x not in obs][:NCHECK]
        ok = len(checks) == NCHECK
        for x in checks:
            w = get(x, checker=True)
            if w is None or f(x) != w:
                ok = False; break
        if not ok:
            info["tried"].append([g, "prediction check failed"]); continue
        sp["scope"] = {"kind": "terminating decomposition" if o["rep"] == "ordered" else "enumerable universe",
                       "coverage": o.get("coverage")}
        info.update(accepted=[g, sp["comb"], sp["pi"], o["rep"]], status=f"OBSERVED(predictions {NCHECK})",
                    out_of_scope_evidence=sum(1 for x in obs if not scope(x)))
        return sp, info
    return None, info
