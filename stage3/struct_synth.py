"""STRUCT (2026-12-05): synthesis of execution structures from generic parts.

A program computes output position i of a sequence task from the whole input x (length n). Parts (none names a
structure; pointers, counters, ranking and search arise only as compositions):
  integers  I (output position), N (input length), 0, 1, 2, FIRST(a) (first position of token a, -1 if none),
            CNT(P) (how many input positions k satisfy P(k, i)), e1 + e2, e1 - e2, e // 2, 2 * e
  predicates on a key position k and a self position p:
            tok[k] == tok[p], tok[k] < tok[p], tok[k] == a, k < p, k > p, P and Q, P or Q
  outputs   READ(e) = x[e] (Python indexing: -1 is the last position); READ(INV(P, e)) = x[first j with CNT_k P(k, j) == e]; CONST(a);
            IF(e1 < e2, out1, out2)
Output length is a learned law len(y) = (a*n + b) // c. Enumeration is bottom-up by size with observational
equivalence (programs equal on the data are kept once). Excluded on purpose: numerals as outputs, stacks, any part
no development task needed.
"""
import time
import wclock
import itertools
import numpy as np


class Over(Exception):
    pass


MAX_FEATS = 6000
NOTFOUND = -10 ** 6       # contract C23: a failed search is no position (stays out of range under the arithmetic)                                    # integer features kept (smallest first); bounds memory


def _law(rows):
    for c in (1, 2):
        for a in (0, 1, 2):
            for b in (-1, 0, 1, 2):
                if all(len(y) == (a * len(x) + b) // c for x, y in rows):
                    return (a, b, c)
    return None


def _L(law, n):
    a, b, c = law
    return (a * n + b) // c


class Synth:
    def __init__(self, rows, deadline, max_rows=300):
        self.deadline = deadline
        self.law = _law(rows)
        if self.law is None:
            raise ValueError("no output length law")
        rows = rows[:max_rows]
        self.rows = rows
        self.alpha = sorted({t for x, _ in rows for t in x})
        self.tid = {t: k for k, t in enumerate(self.alpha)}
        R = len(rows)
        self.n = np.array([len(x) for x, _ in rows])
        self.NM = max(1, int(self.n.max()))
        self.Ls = np.array([_L(self.law, len(x)) for x, _ in rows])
        self.LM = max(1, int(self.Ls.max()))
        self.X = np.full((R, self.NM), -1)
        for r, (x, _) in enumerate(rows):
            self.X[r, :len(x)] = [self.tid[t] for t in x]
        self.outv = sorted({t for _, y in rows for t in y})
        self.oid = {t: k for k, t in enumerate(self.alpha + [t for t in self.outv if t not in self.tid])}
        self.Y = np.full((R, self.LM), -2)
        for r, (_, y) in enumerate(rows):
            self.Y[r, :len(y)] = [self.oid[t] for t in y]
        self.qmask = np.arange(self.LM)[None, :] < self.Ls[:, None]            # valid output positions
        self.kmask = np.arange(self.NM)[None, :] < self.n[:, None]             # valid input positions

    def tick(self):
        if time.process_time() > self.deadline:
            raise Over()

    # ---------------------------------------------------------------- predicates P(k, p) -> (R, NM keys, S selves)
    def _atoms(self, selfpos, selftok):
        """selfpos: (R, S) positions; selftok: (R, S) token ids (-1 where undefined)"""
        K = np.arange(self.NM)[None, :, None]
        tk = self.X[:, :, None]
        sp = selfpos[:, None, :]
        st = selftok[:, None, :]
        at = {("tokeq",): (tk == st) & (st >= 0), ("toklt",): (tk < st) & (st >= 0),
              ("klt",): K < sp, ("kgt",): K > sp}
        for a, k in self.tid.items():
            at[("tokis", a)] = np.broadcast_to(tk == k, (len(self.rows), self.NM, selfpos.shape[1]))
        return at

    def _preds(self, selfpos, selftok):
        at = self._atoms(selfpos, selftok)
        km = self.kmask[:, :, None]
        out, seen = {}, set()

        def add(name, m):
            m = m & km
            h = hash(m.tobytes())
            if h not in seen:
                seen.add(h); out[name] = m
        for nm, m in at.items():
            add(nm, m)
        base = list(out.items())
        for (n1, m1), (n2, m2) in itertools.combinations(base, 2):
            self.tick()
            add(("and", n1, n2), m1 & m2)
            add(("or", n1, n2), m1 | m2)
        # one more level: atom op (atom and atom) - enough for ranking with ties
        ands = [(nm, m) for nm, m in out.items() if nm[0] == "and"]
        for (n1, m1) in base:
            for (n2, m2) in ands:
                self.tick()
                add(("or", n1, n2), m1 | m2)
        return out

    # ---------------------------------------------------------------- integer features at output positions
    def ints(self):
        R, LM = len(self.rows), self.LM
        I = np.broadcast_to(np.arange(LM)[None, :], (R, LM)).astype(int)
        N = np.broadcast_to(self.n[:, None], (R, LM)).astype(int)
        feats, seen = [], set()

        def add(name, v, size):
            if len(feats) >= MAX_FEATS:                     # memory bound (diverse data make many distinct values)
                return
            v = np.asarray(v, dtype=np.int32)
            key = hash(np.where(self.qmask, v, -99999).tobytes())
            if key in seen:
                return
            seen.add(key); feats.append((size, name, v))
        add(("I",), I, 1); add(("N",), N, 1)
        for c in (0, 1, 2):
            add(("C", c), np.full((R, LM), c), 1)
        for a, k in self.tid.items():
            f = np.array([int(np.argmax(self.X[r] == k)) if (self.X[r] == k).any() else NOTFOUND for r in range(R)])
            add(("FIRST", a), np.broadcast_to(f[:, None], (R, LM)), 1)
        # counts with the output position as self (token at i when i < n)
        qt = np.where(I < N, np.take_along_axis(self.X, np.minimum(I, self.NM - 1), 1), -1)
        for pn, pm in self._preds(I, qt).items():
            add(("CNT", pn), pm.sum(1), 2 + (len(pn) > 1))
        atoms = [f for f in feats if f[0] <= 2]           # positions, length, constants, first-of, single counts
        # arithmetic up to size 5, both operand orders
        level = list(atoms)
        for _ in range(3):
            new = []
            for (s1, n1, v1) in level:
                self.tick()
                if s1 + 1 <= 5:
                    new.append((s1 + 1, ("half", n1), v1 // 2))
                    new.append((s1 + 1, ("dbl", n1), 2 * v1))
                for (s2, n2, v2) in atoms:
                    if s1 + s2 + 1 <= 5:
                        new.append((s1 + s2 + 1, ("add", n1, n2), v1 + v2))
                        new.append((s1 + s2 + 1, ("sub", n1, n2), v1 - v2))
                        new.append((s1 + s2 + 1, ("sub", n2, n1), v2 - v1))
            before = len(feats)
            new.sort(key=lambda f: f[0])                   # equal values keep the smallest program
            for s, nm, v in new:
                add(nm, v, s)
            level = feats[before:]
        feats.sort(key=lambda f: f[0])
        return feats

    def read(self, v):
        """x[v] where valid, -3 elsewhere"""
        n = self.n[:, None]
        ok = (v >= -n) & (v < n)                       # Python indexing: -1 is the last position
        idx = np.clip(np.where(v < 0, v + n, v), 0, self.NM - 1)
        return np.where(ok, np.take_along_axis(self.X, idx, 1), -3)

    def run(self):
        target = self.Y
        q = self.qmask
        cands = []                                         # (size, program, correctness bitmap)

        def check(name, size, out):
            wclock.tick("struct_check"); wclock.tick("struct_cell", out.size)
            good = (out == target) | ~q
            if good.all():
                return name
            cands.append((size, name, good))
            return None
        for c in self.outv:
            hit = check(("CONST", c), 1, np.full_like(target, self.oid[c]))
            if hit:
                return hit
        feats = self.ints()
        for s, nm, v in feats:
            self.tick()
            hit = check(("READ", nm), s + 1, self.read(v))
            if hit:
                return hit
        # ranking: x at the first key position j whose count CNT_k P(k, j) equals a small output-side integer
        R = len(self.rows)
        J = np.broadcast_to(np.arange(self.NM)[None, :], (R, self.NM))
        kpreds = self._preds(J, self.X)
        small = [f for f in feats if f[0] <= 3]
        for pn, pm in kpreds.items():
            self.tick()
            cnt = np.where(self.kmask, pm.sum(1), -7)                  # (R, NM) count at each key position j
            for s, nm, v in small:
                eq = cnt[:, None, :] == v[:, :, None]                 # (R, LM, NM)
                has = eq.any(2)
                j = np.argmax(eq, 2)
                out = np.where(has, np.take_along_axis(self.X, j, 1), -3)
                hit = check(("READ", ("INV", pn, nm)), s + 3 + len(pn), out)
                if hit:
                    return hit
        # two-piece programs: IF(e1 < e2, A, B): for each condition (e1 the output position or a small length/search
        # quantity, e2 a small length/search quantity, both of size <= 2), the smallest program right wherever it holds and the smallest right
        # wherever it does not
        cands.sort(key=lambda c: c[0])
        if not cands:
            return None
        W = np.stack([(~c[2])[q] for c in cands]).astype(np.float32)          # where each candidate is wrong
        flat = [f for f in feats if f[0] <= 2]
        pos_free = [f for f in flat if not np.any(f[2] != f[2][:, :1])]          # does not depend on the position
        left = [f for f in flat if f[1] == ("I",)] + pos_free
        seen = set()
        for (sa, na, va) in left:
            for (sb, nb, vb) in pos_free:
                self.tick()
                c = (va < vb)[q]
                key = hash(c.tobytes())
                if key in seen or c.all() or not c.any():
                    continue
                seen.add(key)
                okT = (W @ c.astype(np.float32)) == 0
                okF = (W @ (~c).astype(np.float32)) == 0
                if okT.any() and okF.any():
                    a = int(np.argmax(okT)); b = int(np.argmax(okF))
                    return ("IF", ("lt", na, nb), cands[a][1], cands[b][1])
        return None


# ---------------------------------------------------------------- interpreter (for verification and as a module)
def _ival(e, x, i, tid):
    op = e[0]
    n = len(x)
    if op == "I":
        return i
    if op == "N":
        return n
    if op == "C":
        return e[1]
    if op == "FIRST":
        return x.index(e[1]) if e[1] in x else None          # contract C23: not found is undefined
    if op == "CNT":
        return sum(1 for k in range(n) if _pval(e[1], x, k, i))
    a = _ival(e[1], x, i, tid)
    if a is None:
        return None
    if op == "half":
        return a // 2
    if op == "dbl":
        return 2 * a
    b = _ival(e[2], x, i, tid)
    if b is None:
        return None
    return a + b if op == "add" else a - b


def _tok(x, p):
    return x[p] if p is not None and -len(x) <= p < len(x) else None


def _pval(p, x, k, s):
    op = p[0]
    if op == "and":
        return _pval(p[1], x, k, s) and _pval(p[2], x, k, s)
    if op == "or":
        return _pval(p[1], x, k, s) or _pval(p[2], x, k, s)
    if op == "tokis":
        return x[k] == p[1]
    if op == "klt":
        return k < s
    if op == "kgt":
        return k > s
    ts = _tok(x, s)
    if ts is None:
        return False
    if op == "tokeq":
        return x[k] == ts
    if op == "toklt":
        return ORDER(x[k]) < ORDER(ts)
    raise ValueError(op)


ORDER = lambda t: t                                          # set per synthesis to the training token order


def _oval(o, x, i):
    op = o[0]
    if op == "CONST":
        return o[1]
    if op == "IF":
        c = o[1]
        a, b = _ival(c[1], x, i, None), _ival(c[2], x, i, None)
        if a is None or b is None:
            return None
        return _oval(o[2] if a < b else o[3], x, i)
    e = o[1]
    if e[0] == "INV":
        target = _ival(e[2], x, i, None)
        if target is None:
            return None
        wclock.tick("struct_inv", len(x) * len(x))
        for j in range(len(x)):
            if sum(1 for k in range(len(x)) if _pval(e[1], x, k, j)) == target:
                return x[j]
        return None
    return _tok(x, _ival(e, x, i, None))


def run_program(prog, law, x):
    x = tuple(x)
    L = _L(law, len(x))
    wclock.tick("struct_elem", L)
    out = tuple(_oval(prog, x, i) for i in range(L))
    return None if any(t is None for t in out) else out


class StructModule:
    """a synthesized program as a one-argument library module"""
    def __init__(self, name, prog, law, order):
        self.name, self.prog, self.law, self.order = name, prog, law, dict(order)
        self.arity, self.kind, self.memo = 1, "struct", {}
        self.spec = {"name": name, "kind": "struct", "program": repr(prog), "law": law,
                     "token_order": sorted(self.order.items(), key=lambda kv: kv[1])}     # contract C24

    def call_many(self, args):
        global ORDER
        ORDER = lambda t, o=self.order: o.get(t, len(o))
        return [run_program(self.prog, self.law, a[0]) if a[0] is not None else None for a in args]


def synthesize(pairs, budget):
    """pairs: [(x tokens, y tokens)]; returns (program, law, token order) or None"""
    global ORDER
    t0 = time.process_time()
    try:
        s = Synth(pairs, t0 + budget)
    except ValueError:
        return None
    order = {t: k for k, t in enumerate(s.alpha)}
    try:
        prog = s.run()
    except Over:
        return None
    if prog is None:
        return None
    ORDER = lambda t: order.get(t, len(order))
    if all(run_program(prog, s.law, x) == tuple(y) for x, y in pairs):
        return prog, s.law, order
    return None
