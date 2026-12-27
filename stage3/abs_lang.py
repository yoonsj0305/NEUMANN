"""Concepts as language (ABS study, results/L3/ABS_CONTRACT.md). A concept is a term with at most two holes, extracted from
several solutions. It becomes one more operation (holes) or one more leaf (no hole) of the unchanged enumeration.
  term      "x" "r1" "r2" "r3" (the problem's own quantities), "#0" "#1" (holes), (op, term[, term]) with nsub's operations
  concept   {"name", "arity", "body"}: body written in base operations only
Learners (each sees only the learner's own solutions):
  form(sols)          the rule under test. Which concepts to keep is decided by the work of the enumeration itself: reaching a term of
                      s operations takes about (candidates per vector)^(s-1) x (applications per vector), so its code length is
                      (s-1) log2(candidates) + log2(applications). A new concept shortens the solutions that contain it and makes every
                      other operation of every solution dearer. A concept is kept if solutions plus library become shorter. No
                      threshold, no count, no parameter. What a solution contains is decided by values on the problem's
                      observations (P3), not by spelling.
  stitch(sols, K)     strong baseline: Stitch (Bowers et al., POPL 2023; stitch_core 0.1.29) on the same solutions
  shadow(lang, seed)  control: random concepts of the same shapes (holes, leaves, numbers of unary and binary operations)"""
import itertools, math, random
import numpy as np
from nsub.sem import _U, _B, BOUND
LEAVES = ("x", "r1", "r2", "r3")
UN, BN = list(_U), list(_B)
FB = float(BOUND)


def ops(t):
    return 0 if isinstance(t, str) else 1 + sum(ops(c) for c in t[1:])


def leaves(t):
    return [t] if isinstance(t, str) else [x for c in t[1:] for x in leaves(c)]


def subst(t, m):
    return m.get(t, t) if isinstance(t, str) else (t[0],) + tuple(subst(c, m) for c in t[1:])


class Lang:
    """an ordered list of concepts; the empty list is nsub's language"""
    def __init__(self, concepts=()):
        self.c = [dict(name=f"c{i}", arity=c["arity"], body=c["body"]) for i, c in enumerate(concepts)]
        self.by = {c["name"]: c for c in self.c}
        self.key = repr([(c["arity"], c["body"]) for c in self.c])

    def expand(self, t):
        """the same term in base operations"""
        if isinstance(t, str):
            return self.by[t]["body"] if t in self.by else t
        a = tuple(self.expand(c) for c in t[1:])
        return subst(self.by[t[0]]["body"], {f"#{i}": x for i, x in enumerate(a)}) if t[0] in self.by else (t[0],) + a

    def counts(self):
        return [sum(c["arity"] == a for c in self.c) for a in (0, 1, 2)]


def step_bits(C):
    """log2 of the candidates and of the operation applications (per observation) that one vector of the level below brings in: unary
    operations, and binary ones with a leaf on either side; a concept counts as one candidate and costs its operations"""
    m = [sum(c["arity"] == a for c in C) for a in (0, 1, 2)]; k = [sum(ops(c["body"]) for c in C if c["arity"] == a) for a in (0, 1, 2)]
    return math.log2(5 + m[1] + 2 * (7 + m[2]) * (4 + m[0])), math.log2(5 + k[1] + 2 * (7 + k[2]) * (4 + m[0]))


# ---------------------------------------------------------------- values (float64, exact below 2^53; invalid = nan)
def _un(o, a):
    r = a + 1 if o == "inc" else np.maximum(a - 1, 0) if o == "dec" else 2 * a if o == "dbl" else np.floor(a / 2) if o == "half" else a * a
    return np.where(r > FB, np.nan, r)


def _bi(o, a, b):
    if o in ("div", "mod"):
        z = np.where(b == 0, np.nan, b); q = np.floor(a / z); r = q if o == "div" else a - q * z
    else:
        r = a + b if o == "add" else np.maximum(a - b, 0) if o == "sub" else a * b if o == "mul" else np.maximum(a, b) if o == "max" else np.minimum(a, b)
        r = np.where(np.isnan(a) | np.isnan(b), np.nan, r)
    return np.where(r > FB, np.nan, r)


def value(t, env):
    if isinstance(t, str):
        return env[t]
    a = value(t[1], env)
    return _un(t[0], a) if len(t) == 2 else _bi(t[0], a, value(t[2], env))


class Solution:
    """a solved problem as the learner sees it: its term in base operations and the observations it was fitted on (also used for
    the body of a concept, whose observations are the probe inputs and whose leaves include its holes)"""
    def __init__(self, term, base, names=LEAVES):
        self.t = term
        self.env = {k: np.array(base[k], dtype=float) for k in names}
        self.v, self.sub = {}, []                          # vectors in order of appearance; (vector, operand vectors) of the term itself
        for l in names:
            self.v.setdefault(tuple(self.env[l]), 0)
        self._ls = {tuple(self.env[l]) for l in names}
        self._walk(term)
        self.keys = list(self.v); self.mat = np.array(self.keys)
        self.pos = {k: i for i, k in enumerate(self.keys)}
        self.root = self.pos[tuple(value(term, self.env))]
        self.own = [(self.pos[u], [self.pos[a] for a in A]) for u, A in self.sub]

    def _walk(self, t):
        u = tuple(value(t, self.env))
        if not isinstance(t, str):
            A = [self._walk(c) for c in t[1:]]
            self.v.setdefault(u, 0); self.sub.append((u, A))
        return u

    def edges(self, c):
        """uses of a concept inside this solution, by values: [(result, operands)] over the vectors that occur in it"""
        a, n = c["arity"], len(self.keys)
        env = dict(self.env)
        if a == 0:
            w = value(c["body"], env)[None, :]; idx = [()]
        elif a == 1:
            w = value(c["body"], {**{k: v[None, :] for k, v in env.items()}, "#0": self.mat}); idx = [(i,) for i in range(n)]
        else:
            w = value(c["body"], {**{k: v[None, :] for k, v in env.items()}, "#0": np.repeat(self.mat, n, 0), "#1": np.tile(self.mat, (n, 1))})
            idx = [(i, j) for i in range(n) for j in range(n)]
        w = np.broadcast_to(w, (len(idx), self.mat.shape[1])); out = []
        for q in np.nonzero(~np.isnan(w).any(1))[0]:
            j = self.pos.get(tuple(w[q]))
            if j is not None and j >= 0 and self.keys[j] not in self._ls and j not in idx[q]:
                out.append((j, list(idx[q])))
        return out

    def size(self, E):
        """fewest operations that give the solution's values, with the uses E of concepts available"""
        n = len(self.keys); d = [0 if self.keys[i] in self._ls else 10 ** 6 for i in range(n)]
        ed = self.own + E; ch = True
        while ch:
            ch = False
            for u, A in ed:
                w = 1 + sum(d[a] for a in A) if A else 0
                if w < d[u]:
                    d[u] = w; ch = True
        return d[self.root]


# ---------------------------------------------------------------- candidates: common parts of the learner's own solutions
def patterns(u, env, kmax=6):
    """every term with at most two holes that u is an instance of (parts replaced by holes; equal values may share a hole)"""
    def gen(t):
        """[(pattern with hole objects)] where a hole is ("?", vector)"""
        v = tuple(value(t, env)); out = [("?", v)]
        if isinstance(t, str):
            return out + [t]
        kids = [gen(c) for c in t[1:]]
        for ks in itertools.product(*kids):
            if sum(_ops(k) for k in ks) + 1 <= kmax:
                out.append((t[0],) + ks)
        return out

    def _ops(t):
        return 0 if isinstance(t, str) or t[0] == "?" else 1 + sum(_ops(c) for c in t[1:])

    def holes(t):
        return [] if isinstance(t, str) else [t] if t[0] == "?" else [h for c in t[1:] for h in holes(c)]

    def name(t, lab, it):
        if isinstance(t, str):
            return t
        return f"#{lab[next(it)]}" if t[0] == "?" else (t[0],) + tuple(name(c, lab, it) for c in t[1:])
    res = set()
    for p in gen(u):
        if isinstance(p, str) or p[0] == "?":
            continue
        H = holes(p)
        if len(H) > 5:
            continue
        for lab in itertools.product((0, 1), repeat=len(H)):   # which hole each open place belongs to; equal label needs equal values
            if (lab and lab[0] != 0) or any(lab[i] == lab[j] and H[i][1] != H[j][1] for i in range(len(H)) for j in range(i)):
                continue
            res.add(name(p, lab, iter(range(len(H)))))
    return res


class Probe:
    """fixed inputs on which concepts are compared as functions"""
    def __init__(self, n=96, seed="ABS-PROBE"):
        r = random.Random(seed); pick = lambda: float(r.choice((r.randint(0, 9), r.randint(0, 60), r.randint(0, 900))))
        self.e = {k: np.array([pick() for _ in range(n)]) for k in ("#0", "#1") + LEAVES}
        self.swap = {**self.e, "#0": self.e["#1"], "#1": self.e["#0"]}
        self.alt = {h: {**self.e, h: np.array([pick() for _ in range(n)])} for h in ("#0", "#1")}
        self.small = {}
        A = ("#0", "#1") + LEAVES
        for l in A:
            self.small[self._k(value(l, self.e))] = 0
        for o in UN:
            for l in A: self.small.setdefault(self._k(value((o, l), self.e)), 1)
        for o in BN:
            for l in A:
                for q in A: self.small.setdefault(self._k(value((o, l, q), self.e)), 1)

    @staticmethod
    def _k(v):
        return np.where(np.isnan(v), -1.0, v).tobytes()

    def look(self, body):
        """(identity as a function up to the order of the holes, arity) or None if it is no new concept: undefined on most
        inputs, independent of a hole, or already one base operation (or none)"""
        h = sorted({l for l in leaves(body) if l[0] == "#"}); v = value(body, self.e); k = self._k(v)
        if np.isnan(v).mean() > 0.5 or k in self.small or any(self._k(value(body, self.alt[q])) == k for q in h):
            return None
        return (min(k, self._k(value(body, self.swap))) if len(h) == 2 else k), len(h)

    def raw(self, body):
        """identity as a function, for any body"""
        k = self._k(value(body, self.e))
        return min(k, self._k(value(body, self.swap))) if len({l for l in leaves(body) if l[0] == "#"}) == 2 else k


PROBE = Probe()


def form(sols, kmax=6, detail=None):
    """concepts that make the learner's own solutions cheaper to reach, in log2 of the enumerator's work, library included"""
    S = [s for s in sols if ops(s.t) > 0]
    cand, seen_in = {}, {}
    for n_, s in enumerate(S):
        def parts(t):
            if not isinstance(t, str):
                yield t
                for c in t[1:]:
                    yield from parts(c)
        for u in set(parts(s.t)):
            for p in patterns(u, s.env, kmax):
                if ops(p) < 2:
                    continue
                q = PROBE.look(p)
                if q is None:
                    continue
                seen_in.setdefault(q[0], set()).add(n_)
                if q[0] not in cand or (ops(p), repr(p)) < (ops(cand[q[0]]["body"]), repr(cand[q[0]]["body"])):
                    cand[q[0]] = {"arity": q[1], "body": p}
    C = sorted((c for q, c in cand.items() if len(seen_in[q]) >= 2), key=lambda c: (ops(c["body"]), repr(c["body"])))   # common to two solutions
    E = [[s.edges(c) for s in S] for c in C]
    keep = list(range(len(C)))
    lib, best, B, EB = [], None, {}, {}

    def bodies(L):
        """operations needed to write the library itself: each body may use the concepts that are smaller than it"""
        tot = 0
        for i in L:
            if i not in B:
                ok = ~np.isnan(value(C[i]["body"], PROBE.e)); B[i] = Solution(C[i]["body"], {k: v[ok] for k, v in PROBE.e.items()}, ("#0", "#1") + LEAVES)
            e = []
            for j in L:
                if ops(C[j]["body"]) < ops(C[i]["body"]):
                    if (i, j) not in EB:
                        EB[i, j] = B[i].edges(C[j])
                    e += EB[i, j]
            tot += B[i].size(e) if e else ops(C[i]["body"])
        return tot

    def J(L):
        cand_bits, work_bits = step_bits([C[i] for i in L]); tot = cand_bits * bodies(L)
        for j, s in enumerate(S):
            e = [x for i in L for x in E[i][j]]; z = s.size(e) if e else ops(s.t)
            tot += (z - 1) * cand_bits + work_bits if z else 0
        return tot
    best = J([])
    start = best
    while True:
        g = [(J(lib + [i]), i) for i in keep if i not in lib]
        g += [(J([x for x in lib if x != i]), -1 - i) for i in lib]
        if not g or min(g)[0] >= best - 1e-9:
            break
        best, i = min(g)
        lib = lib + [i] if i >= 0 else [x for x in lib if x != -1 - i]
    if detail is not None:
        detail.update(candidates=len(cand), common=len(C), bits_before=start, bits_after=best, uses=[sum(bool(e) for e in E[i]) for i in lib])
    return Lang([C[i] for i in lib])


# ---------------------------------------------------------------- strong baseline: Stitch
def sexp(t):
    return t if isinstance(t, str) else "(" + " ".join([t[0]] + [sexp(c) for c in t[1:]]) + ")"


def _read(s):
    tok = s.replace("(", " ( ").replace(")", " ) ").split(); pos = [0]

    def rd():
        x = tok[pos[0]]; pos[0] += 1
        if x != "(":
            return x
        out = []
        while tok[pos[0]] != ")":
            out.append(rd())
        pos[0] += 1
        return tuple(out)
    return rd()


def ordered(t):
    """arguments of the commutative operations in a fixed order, so that equal parts are spelled equally"""
    if isinstance(t, str):
        return t
    a = [ordered(c) for c in t[1:]]
    return (t[0],) + tuple(sorted(a, key=repr) if t[0] in ("add", "mul", "max", "min") else a)


def stitch(sols, K, order=False, max_arity=2):
    """K abstractions of Stitch at most, first-order (no partial application), in the order it found them. K and the spelling
    (order) were chosen on development groups"""
    from stitch_core import compress
    P = [sexp(ordered(s.t) if order else s.t) for s in sols if ops(s.t) > 0]
    if len(P) < 2:
        return Lang()
    r = compress(P, iterations=K, max_arity=max_arity, no_curried_bodies=True, no_curried_metavars=True, no_mismatch_check=True)   # its internal cost assertion stops the program on some inputs with a repeated hole
    known, out = {}, []

    def full(t):
        if isinstance(t, str):
            return known[t]["body"] if t in known else t
        a = tuple(full(c) for c in t[1:])
        return subst(known[t[0]]["body"], {f"#{i}": x for i, x in enumerate(a)}) if t[0] in known else (t[0],) + a
    for a in r.abstractions:
        b = full(_read(a.body)); known[a.name] = {"arity": a.arity, "body": b}
        if ops(b) >= 2 or a.arity == 0:                    # one operation with a hole would only repeat a base operation
            out.append(known[a.name])
    return Lang(out)


# ---------------------------------------------------------------- control: the same shapes with random content
def shadow(lang, seed):
    out = []
    for i, c in enumerate(lang.c):
        L = leaves(c["body"]); nb = len(L) - 1; nu = ops(c["body"]) - nb; me = PROBE.look(c["body"])
        for t in range(4000):
            r = random.Random(f"{seed}|{c['body']}|{i}|{t}"); pool = L[:]; r.shuffle(pool); it = iter(pool)

            def tree(u, b):
                if u + b == 0:
                    return next(it)
                if r.random() < u / (u + b):
                    return (r.choice(UN), tree(u - 1, b))
                b1 = r.randint(0, b - 1); u1 = r.randint(0, u); a = tree(u1, b1)
                return (r.choice(BN), a, tree(u - u1, b - 1 - b1))
            q = tree(nu, nb); k = PROBE.look(q) if me else (PROBE.raw(q), c["arity"])
            if k is None or k[1] != c["arity"] or np.isnan(value(q, PROBE.e)).mean() > 0.5 or PROBE.raw(q) in [PROBE.raw(c["body"])] + [PROBE.raw(o["body"]) for o in out]:
                continue
            out.append({"arity": c["arity"], "body": q}); break
        else:
            out.append({"arity": c["arity"], "body": c["body"], "failed": True})
    return Lang(out)
