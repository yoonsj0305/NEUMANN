"""Exact abstraction: plan in the residue ring Z/M (M = 7*11*13), 2026-12-03, dev.

Length was too coarse an abstraction (string copies and arithmetic give the same lengths). Here the system asks, once per
module, whether the module is a homomorphism of "value mod M" (base-b numerals, least significant digit first). For the
modules that are, abstract execution is concrete execution on tiny representatives (numbers < M), memoised as data:
the abstract table of a module grows as the system uses it, so the next problem is cheaper.
Planning is then observational-equivalence enumeration in Z/M over a few examples, which is exact up to collisions;
a matching plan is checked on concrete data before it is accepted.
"""
import itertools
import random
import time
import wclock

import ext1
from ext1 import eval_expr

M = 7 * 11 * 13          # L2/L3. Audit 2026-12-03: lambda(1001)=60 so x^(a+60) == x^a (mod 1001) for every x; 28% of
                         # values are non-units; base-2 probes below M made the homomorphism test vacuous.
PROBE_ABOVE_M = False    # L4: probes drawn from [M, M^2) so that "value mod M" is a real reduction
SEQ_PROVEN_EXIT = False  # L7: an output token absent from the input proves no structural program fits (V09)
UNBIASED_VERIFY = False  # L8 (audit V27): verify on an evenly spaced sample of the data, not on the examples sorted
                         # for informativeness (that sample was biased: short binary inputs where y == x)
REC_DEPTH = 1            # L6: recursive inversion depth (1 = invert only the last step, as L3-L5)
INNER = 3                # L6: inner sub-goals are matched against values of size <= INNER
DEEP_CAP = 400_000       # L6: at most this many inner inversions per plan call (then UNKNOWN for this route)
MODS = None              # L5: several small primes > max degree, e.g. (257, 263, 269); None = (M,)


def mods_():
    return MODS or (M,)
# Evidence status (N03). Every property below is learned from finitely many probes, so its status is OBSERVED, never
# PROVEN. OBSERVED properties may ORDER or DEFER candidates; they may not DELETE them for good: a deferred candidate
# comes back when the fast path fails (prune=False). Results carry a status: SOLVED, or UNKNOWN(<reason>).
STATUS = {"HOMO": "OBSERVED", "OPK": "OBSERVED", "SEQF(base modules)": "OBSERVED", "SEQF(programs)": "DERIVED from OBSERVED",
          "LENM": "OBSERVED", "faithful": "OBSERVED"}
POOL_CAP = 60_000     # N08: hard cap on abstract values held per plan call; reaching it returns UNKNOWN(memory)
HOMO = {}        # (module name, base) -> bool          (learned once, pure data)
ATAB = {}        # (module name, base) -> {residues tuple: residue or None}   (abstract table, grows with use)
LENM = {}        # (module name, base) -> (slope list, intercept) rough length model for pruning


def parse(seq, b):
    v = 0
    for i, t in enumerate(seq):
        if not t.isdigit() or int(t) >= b:
            return None
        v += int(t) * b ** i
    return v


def rep(v, b):
    if v == 0:
        return ("0",)
    out = []
    while v:
        out.append(str(v % b)); v //= b
    return tuple(out)


def _learn_module_unsafe(name, m, b, rng, n=12):
    """once per (module, base): is value mod M preserved?  and a rough length model (for pruning only)"""
    key = (name, b)
    if key in HOMO:
        return HOMO[key]
    args = []
    top = max(mods_())
    for _ in range(n):
        if PROBE_ABOVE_M or MODS:
            args.append(tuple(rep(rng.randrange(top, top * top), b) for _ in range(m.arity)))
        else:
            args.append(tuple(rep(rng.randrange(1, b ** rng.randint(1, 6)), b) for _ in range(m.arity)))
    md = mods_()
    reps = {q: [tuple(rep(parse(a, b) % q, b) for a in arg) for arg in args] for q in md}
    try:
        flat = args + [r_ for q in md for r_ in reps[q]]
        outs = m.call_many(flat)
    except Exception:
        HOMO[key] = False
        return False
    big = outs[:n]
    small = {q: outs[n * (1 + j):n * (2 + j)] for j, q in enumerate(md)}
    ok, rows = 0, []
    for i, (arg, o) in enumerate(zip(args, big)):
        if o is None or any(small[q][i] is None for q in md):
            continue
        po = parse(o, b)
        if po is None:
            HOMO[key] = False
            return False
        for q in md:
            ps = parse(small[q][i], b)
            if ps is None or po % q != ps % q:
                HOMO[key] = False
                return False
        ok += 1
        rows.append(([len(a) for a in arg], len(o)))
    HOMO[key] = ok >= n // 2
    if HOMO[key]:
        LENM[key] = _len_lower(rows)
        for q in md:
            ATAB[(name, b, q)] = {tuple(parse(r, b) % q for r in rp): parse(s_, b) % q
                                  for rp, s_ in zip(reps[q], small[q]) if s_ is not None}
    return HOMO[key]



def learn_module(name, m, b, rng, n=12):
    """interrupt-safe wrapper (2026-12-05): if a hard CPU slice interrupts the computation, the facts it was writing
    are removed, so the next call recomputes them instead of reading a half-written value"""
    b = locals().get("b")
    before = [(d, k, k in d) for d, k in [(HOMO, (name, b)), (LENM, (name, b))] + [(ATAB, (name, b, q)) for q in mods_()]]
    try:
        return _learn_module_unsafe(name, m, b, rng, n)
    except BaseException:
        for d, k, had in before:
            if not had:
                d.pop(k, None)
        raise

def _len_lower(rows):
    """monotone lower bound of output length from input lengths: sum-type or max-type, whichever is tighter"""
    best = None
    for kind in ("sum", "max"):
        if kind == "sum":
            X = [r[0] for r in rows]
        else:
            X = [[max(r[0])] for r in rows]
        y = [r[1] for r in rows]
        # least squares by hand (tiny), coefficients clipped at 0 so the bound composes monotonically
        import numpy as np
        A = np.hstack([np.array(X, float), np.ones((len(X), 1))])
        c, *_ = np.linalg.lstsq(A, np.array(y, float), rcond=None)
        c = np.clip(c[:-1], 0, None)
        r = np.array(y, float) - np.array(X, float) @ c
        if best is None or r.max() - r.min() < best[3]:
            best = (kind, [float(v) for v in c], float(r.min()), float(r.max() - r.min()))
    return best[:3]


def len_lo(model, arg_los):
    kind, c, d = model
    if kind == "sum":
        return sum(ci * l for ci, l in zip(c, arg_los)) + d
    return c[0] * max(arg_los) + d


def faithful(td, envp, b, p=7, n=600):
    """metacognition: is this task's output value mod p a function of its inputs' values mod p?  (read from data)"""
    tab, conf, tot = {}, 0, 0
    for pr, y in td.fit_s[:n]:
        e = envp(pr, td.kind, td.k)
        if len(e["X"]) != td.k:
            continue
        xs = [parse(s_, b) for s_ in (e["X"] if td.k > 1 else [e["x"]])]
        py = parse(y, b)
        if py is None or None in xs:
            return False
        key = tuple(v % p for v in xs)
        if key in tab:
            tot += 1
            conf += tab[key] != py % p
        else:
            tab[key] = py % p
    return tot > 20 and conf <= 0.01 * tot


OPK = {}         # (module name, base) -> "add" | "mul" | None : the ring operation the module realises, if any


def _op_kind_unsafe(name, m, b, rng, n=24):
    """once per binary module: is its abstract action u+v or u*v in Z/M?  (checked on random residues, from data)"""
    key = (name, b)
    if key in OPK:
        return OPK[key]
    OPK[key] = None
    if m.arity != 2:
        return None
    kinds = set()
    for q in mods_():
        pairs = [(rng.randrange(q), rng.randrange(q)) for _ in range(n)]
        try:
            outs = abs_call(name, m, b, pairs, q)
        except Exception:
            return None
        if all(o is not None and o == (u + v) % q for (u, v), o in zip(pairs, outs)):
            kinds.add("add")
        elif all(o is not None and o == (u * v) % q for (u, v), o in zip(pairs, outs)):
            kinds.add("mul")
        else:
            kinds.add(None)
    OPK[key] = kinds.pop() if len(kinds) == 1 else None
    return OPK[key]



def op_kind(name, m, b, rng, n=24):
    """interrupt-safe wrapper (2026-12-05): if a hard CPU slice interrupts the computation, the facts it was writing
    are removed, so the next call recomputes them instead of reading a half-written value"""
    b = locals().get("b")
    before = [(d, k, k in d) for d, k in [(OPK, (name, b))]]
    try:
        return _op_kind_unsafe(name, m, b, rng, n)
    except BaseException:
        for d, k, had in before:
            if not had:
                d.pop(k, None)
        raise

def abs_call(name, m, b, arg_res_list, q=None):
    """abstract call on many residue tuples mod q; unknown entries computed concretely on representatives (batched)"""
    q = q or mods_()[0]
    tab = ATAB[(name, b, q)]
    need = [r for r in dict.fromkeys(arg_res_list) if r not in tab]
    if need:
        outs = m.call_many([tuple(rep(v, b) for v in r) for r in need])
        for r, o in zip(need, outs):
            p = parse(o, b) if o is not None else None
            tab[r] = None if p is None else p % q
    return [tab[r] for r in arg_res_list]


def plan_exact(td, act, envp, base, budget=10.0, max_size=9, E=8, verify_n=48, seed=0, prune=True):
    t0 = time.process_time()
    rng = random.Random(seed)
    b = base
    stats = {"homo": 0, "nodes": 0, "faithful": None, "prune": prune, "status": "UNKNOWN(exhausted)"}
    if not faithful(td, envp, b):
        stats["faithful"] = False
        stats["cpu"] = round(time.process_time() - t0, 3)
        return None, 0.0, stats
    stats["faithful"] = True
    mods = {n: m for n, m in act.items() if m.arity <= 4 and learn_module(n, m, b, rng)}
    stats["homo"] = len(mods)
    exs = []
    for p, y in td.fit_s[::max(1, len(td.fit_s) // 400)]:
        e = envp(p, td.kind, td.k)
        if len(e["X"]) == td.k and parse(y, b) is not None:
            exs.append((e, tuple(y)))
    # examples with distinct, non-trivial inputs make the residue signature sharp
    exs.sort(key=lambda ey: (any(parse(s_, b) == 0 for s_ in ey[0]["X"]), -sum(len(s) for s in ey[0]["X"])))
    sig_ex, ver_ex = exs[:E], exs[:verify_n]
    if UNBIASED_VERIFY:
        pool = []
        for p, y in td.fit_s[::max(1, len(td.fit_s) // verify_n)][:verify_n]:
            e_ = envp(p, td.kind, td.k)
            if len(e_["X"]) == td.k:
                pool.append((e_, tuple(y)))
        ver_ex = sig_ex + pool
    if len(sig_ex) < E or not mods:
        stats["cpu"] = round(time.process_time() - t0, 3)
        return None, 0.0, stats
    md = mods_()
    SL = [(i, q) for i in range(E) for q in md]          # signature slots: (example, modulus)
    tgt = tuple(parse(sig_ex[i][1], b) % q for i, q in SL)
    tlen = tuple(len(y) for _, y in sig_ex)
    def too_long(lo):
        return prune and sum(l > t + 0.5 for l, t in zip(lo, tlen)) > E // 4
    leaves = [("x",)] if td.k <= 1 else [("X", i) for i in range(td.k)]
    def leaf_seg(e, lf):
        return e["x"] if lf[0] == "x" else e["X"][lf[1]]
    by_size = {1: []}
    seen = set()
    for lf in leaves:
        sig = tuple(parse(leaf_seg(sig_ex[i][0], lf), b) % q if parse(leaf_seg(sig_ex[i][0], lf), b) is not None else None
                    for i, q in SL)
        ln = tuple(len(leaf_seg(e, lf)) for e, _ in sig_ex)
        if sig not in seen:
            seen.add(sig); by_size[1].append((lf, sig, ln))

    def verify(expr):
        try:
            outs = eval_expr(expr, [e for e, _ in ver_ex], ext1.LIB_CTX)
        except Exception:
            return False
        return all(o is not None and tuple(o) == y for o, (_, y) in zip(outs, ver_ex))

    for lf, sig, _ in by_size[1]:
        if sig == tgt and verify(lf):
            stats["cpu"] = round(time.process_time() - t0, 3)
            return lf, 1.0, stats
    # abstract relevance: modules whose length behaviour, applied once to the inputs, lands nearest the target length
    def rel(name):
        lm = LENM[(name, b)]
        a = mods[name].arity
        err = 0.0
        for i, (e, y) in enumerate(sig_ex):
            segs = [len(s_) for s_ in (e["X"] if td.k > 1 else [e["x"]])]
            arg = (segs * a)[:a]
            err += abs(len_lo(lm, arg) - len(y))
        return err
    names = sorted(mods, key=lambda n: (rel(n), n))
    ring = [(n, op_kind(n, mods[n], b, rng)) for n in names]
    ring = [(n, k) for n, k in ring if k]
    index = {}                                   # signature -> (size, expr): every value built so far

    def close(level):
        """invert the last step: T = A (+|*) B  =>  B = T - A  or  T * A^-1, looked up among values already built"""
        for name, kind in ring:
            for sa in range(1, level + 1):
                for (ea, sa_sig, _) in by_size.get(sa, []):
                    if kind == "add":
                        need = tuple((t - u) % q for t, u, (_, q) in zip(tgt, sa_sig, SL))
                    else:
                        try:
                            need = tuple((t * pow(u, -1, q)) % q for t, u, (_, q) in zip(tgt, sa_sig, SL))
                        except ValueError:
                            continue
                    hit = index.get(need)
                    if hit is None or 1 + sa + hit[0] > max_size:
                        continue
                    expr = ("call", name, ea, hit[1])
                    if verify(expr):
                        return expr
        return None
    def inv(kind, need, asig):
        wclock.tick("plan_node")
        if kind == "add":
            return tuple((t - u) % q for t, u, (_, q) in zip(need, asig, SL))
        if any(u % q == 0 for u, (_, q) in zip(asig, SL)):
            return None
        return tuple((t * pow(u, -1, q)) % q for t, u, (_, q) in zip(need, asig, SL))

    work = [0]

    def gen(need, depth):
        """all ways to reach the abstract value `need`: a built value, or (if depth > 0) op(A, sub-goal)"""
        hit = index.get(need)
        if hit is not None:
            yield hit
        if depth <= 0:
            return
        for name, kind in ring:
            for sa in range(1, INNER + 1):
                for (ea, asig, _) in by_size.get(sa, []):
                    work[0] += 1
                    if work[0] > DEEP_CAP:
                        return
                    n2 = inv(kind, need, asig)
                    if n2 is None:
                        continue
                    for sub in gen(n2, depth - 1):
                        yield (1 + sa + sub[0], ("call", name, ea, sub[1]))

    def close_deep(level):
        """recursive inversion: T = A op (A' op' (... built value)); every candidate is verified concretely"""
        tried = set()
        for name, kind in ring:
            for sa in range(1, level + 1):
                for (ea, asig, _) in by_size.get(sa, []):
                    n2 = inv(kind, tgt, asig)
                    if n2 is None:
                        continue
                    for sub in gen(n2, REC_DEPTH - 1):
                        expr = ("call", name, ea, sub[1])
                        if expr in tried:
                            continue
                        tried.add(expr)
                        if verify(expr):
                            return expr
                        if time.process_time() - t0 > budget or work[0] > DEEP_CAP:
                            return None
        return None

    for lf, sig, _ in by_size[1]:
        index.setdefault(sig, (1, lf))
    stats["closed"] = 0
    for s in range(2, max_size + 1):
        hit = close(s - 1)
        if hit is None and REC_DEPTH > 1 and s - 1 >= INNER:
            hit = close_deep(s - 1)
            if hit is not None:
                stats["deep"] = 1
        if hit is not None:
            stats["closed"] = 1
            stats["cpu"] = round(time.process_time() - t0, 3)
            return hit, 1.0, stats
        cur = []
        for name in names:
            m = mods[name]; a = m.arity
            if s - 1 < a:
                continue
            for parts in _compositions(s - 1, a):
                pools = [by_size.get(q, []) for q in parts]
                if any(not p for p in pools):
                    continue
                lm = LENM[(name, b)]
                combos = []
                for ci, c in enumerate(itertools.product(*pools)):
                    if ci % 512 == 0 and time.process_time() - t0 > budget:
                        stats["status"] = "UNKNOWN(budget)"; stats["cpu"] = round(time.process_time() - t0, 3)
                        return None, 0.0, stats
                    lo = tuple(len_lo(lm, [x[2][i] for x in c]) for i in range(E))
                    if not too_long(lo):                      # lengths only grow: a value already too long is dead
                        combos.append(c + (lo,))
                combos = [c for c in combos]
                if not combos:
                    continue
                K = len(SL)
                combos = [c for c in combos if all(None not in tuple(x[1][j] for x in c[:-1]) for j in range(K))]
                per_q = {}
                for q in md:
                    js = [j for j, (_, qq) in enumerate(SL) if qq == q]
                    lst = [tuple(x[1][j] for x in c[:-1]) for c in combos for j in js]
                    per_q[q] = (js, abs_call(name, m, b, lst, q))
                sigs = [[None] * K for _ in combos]
                for q, (js, outs_q) in per_q.items():
                    w = len(js)
                    for ci_, c in enumerate(combos):
                        for t_, j in enumerate(js):
                            sigs[ci_][j] = outs_q[ci_ * w + t_]
                for j, c in enumerate(combos):
                    sig = tuple(sigs[j])
                    stats["nodes"] += 1
                    if None in sig or sig in seen:
                        continue
                    seen.add(sig)
                    expr = ("call", name) + tuple(x[0] for x in c[:-1])
                    ln = c[-1]
                    if sig == tgt and verify(expr):
                        stats["cpu"] = round(time.process_time() - t0, 3)
                        return expr, 1.0, stats
                    cur.append((expr, sig, ln))
                    index.setdefault(sig, (s, expr))
                    if len(index) > POOL_CAP:
                        stats["status"] = "UNKNOWN(memory)"; stats["cpu"] = round(time.process_time() - t0, 3)
                        return None, 0.0, stats
                if time.process_time() - t0 > budget:
                    stats["status"] = "UNKNOWN(budget)"
                    stats["cpu"] = round(time.process_time() - t0, 3)
                    return None, 0.0, stats
        by_size[s] = cur
    stats["cpu"] = round(time.process_time() - t0, 3)
    return None, 0.0, stats


def _compositions(total, parts):
    if parts == 1:
        yield (total,)
        return
    for first in range(1, total - parts + 2):
        for rest in _compositions(total - first, parts - 1):
            yield (first,) + rest


SEQF = {}        # module name -> does it only rearrange/copy input tokens?  (learned once, pure data)


def _expr_structural(x):
    if not isinstance(x, tuple) or not x:
        return True
    if x[0] == "const":
        return False                                   # a constant brings a token that no input had
    if x[0] == "call":
        callee = ext1.LIB_CTX.get(x[1])
        if callee is None or not seq_faithful(x[1], callee):
            return False
    return all(_expr_structural(y) for y in x[1:] if isinstance(y, tuple))


def _seq_faithful_unsafe(name, m):
    """read from the stored program when there is one (no execution); probe only the base table modules"""
    if name in SEQF:
        return SEQF[name]
    if getattr(m, "kind", "table") == "expr":
        SEQF[name] = False                             # guard against recursion
        SEQF[name] = _expr_structural(m.expr)
        return SEQF[name]
    probes = [(("1", "2"), ("3", "4", "5"), ("6",)), (("7", "3", "1"), ("2", "9"), ("5", "8")), (("4",), ("6", "2"), ("9", "1", "7"))]
    args = [p[:m.arity] for p in probes]
    try:
        outs = m.call_many(args)
    except Exception:
        SEQF[name] = False
        return False
    ok = all(o is not None and set(o) <= {t for a_ in arg for t in a_} for arg, o in zip(args, outs))
    SEQF[name] = ok
    return ok



def seq_faithful(name, m):
    """interrupt-safe wrapper (2026-12-05): if a hard CPU slice interrupts the computation, the facts it was writing
    are removed, so the next call recomputes them instead of reading a half-written value"""
    b = locals().get("b")
    before = [(d, k, k in d) for d, k in [(SEQF, name)]]
    try:
        return _seq_faithful_unsafe(name, m)
    except BaseException:
        for d, k, had in before:
            if not had:
                d.pop(k, None)
        raise

def plan_seq(td, act, envp, budget=10.0, max_size=9, E=4, verify_n=48, prune=True):
    """sequence tasks: abstract value = the exact output on a few examples whose tokens are all distinct (provenance is
    then visible); the free monoid operation (concat) is inverted: T = A.B with A a prefix of T => look up B = rest"""
    wclock.tick("plan_seq")
    t0 = time.process_time()
    stats = {"nodes": 0, "closed": 0, "prune": prune, "status": "UNKNOWN(exhausted)"}
    exs = []
    for p, y in td.fit_s[:600]:
        e = envp(p, td.kind, td.k)
        if len(e["X"]) == td.k:
            toks = [t for s_ in e["X"] for t in s_]
            exs.append((len(set(toks)) / max(1, len(toks)), len(toks), e, tuple(y)))
    # identifiability (audit V25): an input of length 1 cannot show reversal, so prefer examples where every input
    # has length >= 2, then all-distinct tokens, then length
    exs.sort(key=lambda r: (-all(len(s_) >= 2 for s_ in r[2]["X"]), -r[0], -r[1]))
    sig_ex = [(r[2], r[3]) for r in exs[:E]]
    ver_ex = [(r[2], r[3]) for r in exs[:verify_n]]
    if UNBIASED_VERIFY:
        pool = []
        for p, y in td.fit_s[::max(1, len(td.fit_s) // verify_n)][:verify_n]:
            e_ = envp(p, td.kind, td.k)
            if len(e_["X"]) == td.k:
                pool.append((e_, tuple(y)))
        ver_ex = sig_ex + pool
    tgt = tuple(y for _, y in sig_ex)
    tl = [len(y) for y in tgt]
    if SEQ_PROVEN_EXIT and any(not set(y) <= {t for s_ in e["X"] for t in s_} for e, y in sig_ex):
        stats["status"] = "UNKNOWN(proven: output token not in input)"
        stats["cpu"] = round(time.process_time() - t0, 3)
        return None, 0.0, stats
    leaves = [("x",)] if td.k <= 1 else [("X", i) for i in range(td.k)]

    def verify(expr):
        try:
            outs = eval_expr(expr, [e for e, _ in ver_ex], ext1.LIB_CTX)
        except Exception:
            return False
        return all(o is not None and tuple(o) == y for o, (_, y) in zip(outs, ver_ex))

    def done(expr):
        stats["cpu"] = round(time.process_time() - t0, 3)
        return expr, 1.0, stats

    by_size, index = {1: []}, {}
    for lf in leaves:
        sig = tuple((e["x"] if lf[0] == "x" else e["X"][lf[1]]) for e, _ in sig_ex)
        if sig not in index:
            index[sig] = (1, lf); by_size[1].append((lf, sig))
            if sig == tgt and verify(lf):
                return done(lf)
    mods = {n: m for n, m in act.items() if m.arity <= 3 and seq_faithful(n, m)}
    stats["structural"] = len(mods)
    names = sorted(mods)

    def close(level):
        for sa in range(1, level + 1):
            for ea, asig in by_size.get(sa, []):
                if all(len(a) <= len(t) and t[:len(a)] == a for a, t in zip(asig, tgt)):
                    need = tuple(t[len(a):] for a, t in zip(asig, tgt))
                    hit = index.get(need)
                    if hit is not None and 1 + sa + hit[0] <= max_size:
                        expr = ("concat", ea, hit[1])
                        if verify(expr):
                            return expr
        return None

    swork = [0]

    def sgen(need, depth):
        """ways to build the sequence value `need`: a built value, or concat(prefix value, sub-goal)"""
        hit = index.get(need)
        if hit is not None:
            yield hit
        if depth <= 0:
            return
        for sa in range(1, INNER + 1):
            for ea, asig in by_size.get(sa, []):
                swork[0] += 1
                if swork[0] > DEEP_CAP:
                    return
                if all(0 < len(a) < len(t) and t[:len(a)] == a for a, t in zip(asig, need)):
                    rest = tuple(t[len(a):] for a, t in zip(asig, need))
                    for sub in sgen(rest, depth - 1):
                        yield (1 + sa + sub[0], ("concat", ea, sub[1]))

    def close_deep(level):
        tried = set()
        for sub in sgen(tgt, REC_DEPTH):
            if sub[1] in tried:
                continue
            tried.add(sub[1])
            if verify(sub[1]):
                return sub[1]
            if time.process_time() - t0 > budget or swork[0] > DEEP_CAP:
                return None
        return None

    for s in range(2, max_size + 1):
        hit = close(s - 1)
        if hit is None and REC_DEPTH > 1 and s - 1 >= min(INNER, 2):
            hit = close_deep(s - 1)
            if hit is not None:
                stats["deep"] = 1
        if hit is not None:
            stats["closed"] = 1
            return done(hit)
        cur = []
        for name in names:
            m = mods[name]; a = m.arity
            if s - 1 < a:
                continue
            for parts in _compositions(s - 1, a):
                pools = [by_size.get(q, []) for q in parts]
                if any(not p for p in pools):
                    continue
                combos = list(itertools.product(*pools))
                calls = [tuple(c_[1][i] for c_ in c) for c in combos for i in range(E)]
                try:
                    outs = m.call_many(calls)
                except Exception:
                    continue
                for j, c in enumerate(combos):
                    sig = tuple(outs[j * E:(j + 1) * E])
                    stats["nodes"] += 1
                    if None in sig or sig in index or (prune and any(len(o) > l for o, l in zip(sig, tl))):
                        continue
                    expr = ("call", name) + tuple(c_[0] for c_ in c)
                    index[sig] = (s, expr); cur.append((expr, sig))
                    if len(index) > POOL_CAP:
                        stats["status"] = "UNKNOWN(memory)"; stats["cpu"] = round(time.process_time() - t0, 3)
                        return None, 0.0, stats
                    if sig == tgt and verify(expr):
                        return done(expr)
            if time.process_time() - t0 > budget:
                stats["cpu"] = round(time.process_time() - t0, 3)
                return None, 0.0, stats
        by_size[s] = cur
    stats["cpu"] = round(time.process_time() - t0, 3)
    return None, 0.0, stats
