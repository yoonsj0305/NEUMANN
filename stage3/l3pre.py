"""AR32: input conditions ("preimage structure") acquired from the system's own operations, not given per operation.
For a goal t(x, c) = y the admissible constants form a set C = {c | t(x, c) = y}. The set is computed backward through
the term, operation by operation, from the operation's graph tabulated by executing it on the domain's verified universe
(nat: 0..4095). Nothing about any operation is hand-written: the same code serves every operation and every domain that
has a finite universe. A condition is exact inside the universe; outside it nothing is claimed ("tail": unknown).
Tables are knowledge: keyed by (domain, operation, known argument, side), built once and reused."""
import time
import loop2, loop3

STATS = {"tables_built": 0, "table_cpu": 0.0, "table_reused": 0, "evicted": 0}
MAX_TABLES = 1500     # AR32 run 2: bounded store (run 1 exhausted memory); least recently used tables are dropped


class PreKnowledge:
    def __init__(self, dom, universe=None):
        self.dom = dom
        loop3.set_dom(dom)
        self.U = list(universe if universe is not None else (loop2.DOM.get("universe") or []))
        self.Uset = set(self.U)
        self.tab = {}

    def extend(self, universe):
        """AR33: a larger verified range (tables rebuilt lazily; old tables dropped since their range is smaller)"""
        if len(universe) > len(self.U):
            self.U = list(universe); self.Uset = set(self.U); self.tab = {}

    def _table(self, key, f):
        if key in self.tab:
            STATS["table_reused"] += 1
            v = self.tab.pop(key); self.tab[key] = v       # most recently used last
            return v
        if len(self.tab) >= MAX_TABLES:
            self.tab.pop(next(iter(self.tab))); STATS["evicted"] += 1
        t0 = time.process_time()
        pre = {}
        for v in self.U:
            try:
                w = f(v)
            except Exception:
                w = None
            if w is not None:
                pre.setdefault(w, []).append(v)
        self.tab[key] = pre
        STATS["tables_built"] += 1; STATS["table_cpu"] += time.process_time() - t0
        return pre

    def pre_unary(self, op, y):
        return self._table(("u", op), loop2.UNARY[op]).get(y, [])

    def pre_binary(self, op, a, right, y):
        """values v of the unknown argument with op(a, v) = y (right) or op(v, a) = y (left)"""
        g = loop2.BINARY[op]
        f = (lambda v, a=a: g(a, v)) if right else (lambda v, a=a: g(v, a))
        return self._table(("b", op, a, right), f).get(y, [])


def has_r(t):
    return t == "r" or (isinstance(t, tuple) and any(has_r(a) for a in t[1:]))


def ev(t, x):
    """value of an r-free term of u at x"""
    if t == "u":
        return x
    try:
        if len(t) == 2:
            a = ev(t[1], x); return None if a is None else loop2.UNARY[t[0]](a)
        a, b = ev(t[1], x), ev(t[2], x)
        return None if a is None or b is None else loop2.BINARY[t[0]](a, b)
    except Exception:
        return None


def condition(K, t, x, y, cap=4096):
    """{c in universe : t(x, c) = y} for a term t in which r occurs once"""
    if t == "r":
        return {y} if y in K.Uset else set()
    if len(t) == 2:
        out = set()
        for v in K.pre_unary(t[0], y):
            out |= condition(K, t[1], x, v)
            if len(out) >= cap:
                break
        return out
    op, a, b = t
    if has_r(a):
        known = ev(b, x)
        if known is None:
            return set()
        vs = K.pre_binary(op, known, False, y); sub = a
    else:
        known = ev(a, x)
        if known is None:
            return set()
        vs = K.pre_binary(op, known, True, y); sub = b
    out = set()
    for v in vs:
        out |= condition(K, sub, x, v)
        if len(out) >= cap:
            break
    return out


def side_terms(k):
    """r-free terms of u with exactly k operation nodes"""
    if k == 0:
        return ["u"]
    out = [(f, s) for f in loop2.UNARY for s in side_terms(k - 1)]
    for i in range(k):
        for a in side_terms(i):
            for b in side_terms(k - 1 - i):
                out += [(g, a, b) for g in loop2.BINARY]
    return out


def shapes(k):
    """terms with exactly k operation nodes in which r occurs exactly once"""
    if k == 0:
        return ["r"]
    out = [(f, s) for f in loop2.UNARY for s in shapes(k - 1)]
    for i in range(k):
        for s in shapes(i):
            for side in side_terms(k - 1 - i):
                out += [(g, s, side) for g in loop2.BINARY] + [(g, side, s) for g in loop2.BINARY]
    return out


def admissible(K, xs, ys, kmax=3):
    """per shape (size <= kmax): the set of constants c with t(x_i, c) = y_i for every observation (exact in the
    universe). Returns {shape: frozenset} for the shapes with a non-empty set, and the number of shapes tried."""
    res, n = {}, 0
    for k in range(kmax + 1):
        for t in shapes(k):
            n += 1
            C = None
            for x, y in zip(xs, ys):
                S = condition(K, t, x, y)
                C = S if C is None else (C & S)
                if not C:
                    break
            if C:
                res[t] = frozenset(C)
    return res, n
