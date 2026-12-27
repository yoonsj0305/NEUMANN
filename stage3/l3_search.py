"""L3-SR0 learner side: goal-directed M0 synthesis on concrete machine states, then abstraction into combinators.

One enumerator principle for both levels (point 9 of the 2026-12-09 20:00 directive):
  states are the concrete machine states on the task's training inputs; best-first by cost; the target is checked
  BEFORE de-duplication; de-duplication is by the full concrete state vector (observational equivalence on states).
Tokens: M0 atoms (cost 1), ("P", i) = apply unary object program pool[i] (cost 1 + size), ("Q", j) = apply two-variable
object term qpool[j] (cost 1 + size), ("IF", A, B) only in tail position (each branch solved as a sub-problem on its
examples), ("LOOP", A) with straight-line bodies.
A found program is abstracted: its pool references become holes -> a combinator (pure data) + the fills.
This file must not import l3_ref.py (contract G0-b).
"""
import heapq, itertools
import l3_m0 as M


# SR1 arm flags (defaults reproduce SR0; set by l3_dev.py from the command line)
FLAGS = {"exact_keys": False, "nested_if": False, "lib_combos": None}


def KEY(x):
    """de-duplication key: the exact state (SR1, no false merging) or its 64-bit hash (SR0)"""
    return x if FLAGS["exact_keys"] else hash(x)


LIB_TOP = 6          # library tokens: holes filled from the 6 cheapest pool entries each (bounded branching)


def if_blocks(toks, frag_len=2, pair_cost=4):
    """SR1 (b): IF{A}{B} blocks usable anywhere (main path and loop bodies, nesting depth 1). A, B: straight-line
    fragments of <= frag_len tokens, block-free; cost(A) + cost(B) <= pair_cost; A != B. Typing is checked by
    execution (a block on a non-bool top fails at once)."""
    frags = [((), 0)]
    layer = [((), 0)]
    for _ in range(frag_len):
        layer = [(f + (t,), c + tc) for f, c in layer for t, tc in toks if c + tc <= pair_cost]
        frags += layer
    out = []
    for A, ca in frags:
        for B, cb in frags:
            if A != B and ca + cb <= pair_cost:
                out.append((("IF", A, B), 1 + ca + cb))
    return out


def grew(a, b, limit):
    """True when a straight-line step pushed some stack above `limit` (and above where it was)"""
    return any(len(t) > limit and len(t) > len(s) for s, t in zip(a, b))


def push(pq, cnt, c, node):
    heapq.heappush(pq, (c, next(cnt), node))


class Search:
    def __init__(self, P_fns, P_cost, Q_fns, Q_cost, max_cost=22, budget=200000, body_len=5, if_depth=1,
                 lib=None, oracle=False, allowed=None):
        self.P, self.Pc, self.Q, self.Qc = P_fns, P_cost, Q_fns, Q_cost
        self.max_cost, self.budget, self.body_len, self.if_depth = max_cost, budget, body_len, if_depth
        self.lib = lib or []            # acquired combinators: (comb, n_P, n_Q) used as single tokens with fills
        self.expanded = 0
        self.oracle_fn, self.inputs = None, ()
        self.accept_fn, self.rejected = None, 0
        self.line_depth = 4                      # S0 resource bound: straight-line stack depth (loops may exceed)
        self.want, self.found = 1, []    # collect up to `want` top-level solutions in cost order
        self.deep_fn, self.deep_left, self.deep_seen, self.deep_calls = None, 0, set(), 0
        self.P, self.Pc, self.Q, self.Qc = list(P_fns), list(P_cost), list(Q_fns), list(Q_cost)
        self.terms = []
        self.toks = [(a, 1) for a in M.ATOMS] + [(("P", i), 1 + c) for i, c in enumerate(P_cost)] + \
                    [(("Q", j), 1 + c) for j, c in enumerate(Q_cost)] + ([("Y", 1)] if oracle else [])
        if allowed is not None:
            self.toks = [(t, c) for t, c in self.toks if t in M.ATOMS or t in allowed]
        self.if_evals = 0
        if FLAGS["nested_if"]:
            self.toks = self.toks + if_blocks([(t, c) for t, c in self.toks if t != "Y"])
        self.sketch_fn, self.sketch_left, self.sketch_calls, self.sketch_seen = None, 0, 0, set()

    # ------------------------------------------------------------ concrete execution
    def step(self, sv, prog):
        out = []
        for i, st in enumerate(sv):
            s = list(st)
            if self.oracle_fn is not None:          # the oracle never answers the example's own input
                x0 = self.inputs[i]
                M.ORACLE[0] = lambda v, x0=x0: None if v == x0 else self.oracle_fn(v)
            try:
                M._run(prog, s, self.P, self.Q, [M.MAX_STEPS])
            except (M.Halt, IndexError, TypeError, ValueError, ZeroDivisionError, OverflowError, RecursionError):
                return None
            if len(s) > M.MAX_DEPTH:
                return None
            out.append(tuple(s))
        return tuple(out)

    @staticmethod
    def done(sv, ys):
        return all(len(s) == 1 and s[0] == y for s, y in zip(sv, ys))

    # ------------------------------------------------------------ best-first search
    def solve(self, xs, ys, cost_cap=None):
        self.inputs = tuple(xs)
        return self.solve_from(tuple((x,) for x in xs), list(ys), self.max_cost if cost_cap is None else cost_cap, 0)

    def solve_from(self, start, ys, cap, depth):
        """best-first with lazy successor generation. Node kinds:
          ("m", prog, sv)            program prefix and its state vector
          ("b", prog, sv0, body, sv1) open LOOP started at sv0; body prefix brings the first iteration to sv1
          ("g", parent, i)           generator: the i-th cheapest successor of a popped parent (keeps the queue small)
        Closing a body (bool on every stack) runs the whole loop from sv0. Target is checked before de-duplication."""
        if self.done(start, ys):
            # the empty program fits the training data: at the top level it goes through acceptance like any
            # other solution (SR2 fix: it used to bypass collect(), so the attempt reported "not found")
            if depth > 0 or self.collect((), 0):
                return (), 0
        cache = {}
        def succs_of(n):
            k = n[0]
            if k not in cache:
                cache[k] = self._succs(n)
            return cache[k]
        cnt = itertools.count()
        pq = [(0, next(cnt), ("m", (), start))]
        best = {KEY(("m", start)): 0}
        none = (None, None)
        def finish():
            return self.found[0] if self.found and depth == 0 else none
        while pq:
            c, _, node = heapq.heappop(pq)
            kind = node[0]
            if kind == "g":
                _, (pc, pnode), i = node
                if i + 1 < len(succs_of(pnode)):
                    heapq.heappush(pq, (pc + succs_of(pnode)[i + 1][1], next(cnt), ("g", (pc, pnode), i + 1)))
                toks_i, tc = succs_of(pnode)[i]
                self.expanded += 1
                if type(toks_i) is tuple and toks_i and type(toks_i[0]) is tuple and toks_i[0][0] == "IF":
                    self.if_evals += 1
                if self.expanded > self.budget:
                    return finish()
                if pnode[0] == "m":
                    _, prog, sv = pnode
                    if toks_i == "OPEN":
                        key = ("b", sv, sv)
                        if best.get(KEY(key), 1e9) > c:
                            best[KEY(key)] = c
                            push(pq, cnt, c, ("b", prog, sv, (), sv))
                        continue
                    sv2 = self.step(sv, self.expand(toks_i))
                    if sv2 is None:
                        continue
                    if grew(sv, sv2, self.line_depth):    # straight-line code may not build deep stacks
                        continue
                    p2 = prog + toks_i
                    if self.done(sv2, ys):
                        if depth > 0 or self.collect(p2, c):
                            return p2, c
                        continue
                    if best.get(KEY(("m", sv2)), 1e9) <= c:
                        continue
                    best[KEY(("m", sv2))] = c
                    push(pq, cnt, c, ("m", p2, sv2))
                else:
                    _, prog, sv0, body, sv1 = pnode
                    t = toks_i[0]
                    s2 = self.step(sv1, (t,))
                    if s2 is None or grew(sv1, s2, max(len(st) for st in sv0) + self.line_depth - 1):
                        continue
                    b2 = body + (t,)
                    if all(st and M._isb(st[-1]) for st in s2):   # close the loop: run it whole from sv0
                        loop = ("LOOP", b2)
                        sv2 = self.step(sv0, (loop,))
                        if sv2 is not None:
                            p2 = prog + (loop,)
                            if self.done(sv2, ys):
                                if depth > 0 or self.collect(p2, c):
                                    return p2, c
                            elif best.get(KEY(("m", sv2)), 1e9) > c:
                                best[KEY(("m", sv2))] = c
                                push(pq, cnt, c, ("m", p2, sv2))
                    if len(b2) < self.body_len:
                        # a body prefix is identified by its effect on the first-iteration state AND on the same
                        # stacks with 1-3 top values removed (later iterations see other stack contents); keying on the
                        # first iteration alone merged DROP with a fold step (dev change 1, recorded)
                        key = ("b", sv0, s2, tuple(self.step(tuple(st[:-k] for st in sv0 if len(st) > k), b2)
                                                   for k in (1, 2, 3)))
                        if best.get(KEY(key), 1e9) > c:
                            best[KEY(key)] = c
                            push(pq, cnt, c, ("b", prog, sv0, b2, s2))
                continue
            # a popped "m" or "b" node: schedule its successors lazily
            if kind == "m":
                _, prog, sv = node
                if best.get(KEY(("m", sv)), 1e9) < c:
                    continue
                if depth < self.if_depth and all(st and M._isb(st[-1]) for st in sv):
                    T = [i for i, st in enumerate(sv) if st[-1][1]]
                    F = [i for i, st in enumerate(sv) if not st[-1][1]]
                    if T and F:
                        res = self.split(sv, ys, T, F, cap - c - 1, depth)
                        if self.expanded > self.budget:
                            return finish()
                        if res is not None:
                            A, B, ca = res
                            p2 = prog + (("IF", A, B),)
                            if depth > 0 or self.collect(p2, c + 1 + ca):
                                return p2, c + 1 + ca
            if kind == "m" and self.deep_fn is not None and self.deep_left > 0:
                # terminal completion: the remaining stack -> target as one object term (bottom-up, OE, target first)
                _, prog, sv = node
                ks = {len(st) for st in sv}
                hk = KEY(sv)
                if len(ks) == 1 and ks.pop() in (1, 2) and hk not in self.deep_seen and \
                        not any(M._isb(v) for st in sv for v in st):
                    self.deep_seen.add(hk); self.deep_left -= 1; self.deep_calls += 1
                    r = self.deep_fn(sv, ys, cap - c - 1)
                    if r is not None:
                        t, tc = self.register(*r)
                        p2 = prog + (t,)
                        if depth > 0 or self.collect(p2, c + 1 + tc):
                            return p2, c + 1 + tc
            if kind == "m" and self.sketch_fn is not None and self.sketch_left > 0:
                _, prog, sv = node
                hk = KEY(sv)
                if hk not in self.sketch_seen:
                    self.sketch_seen.add(hk); self.sketch_left -= 1; self.sketch_calls += 1
                    r = self.sketch_fn(self, sv, ys, cap - c)
                    if r is not None:
                        toks2, tc = r
                        p2 = prog + toks2
                        if depth > 0 or self.collect(p2, c + tc):
                            return p2, c + tc
            sl = succs_of(node)
            if sl and c + sl[0][1] <= cap:
                heapq.heappush(pq, (c + sl[0][1], next(cnt), ("g", (c, node), 0)))
        return finish()

    def _succs(self, node, cap_room=None):
        if node[0] == "m":
            out = [((t,), tc) for t, tc in self.toks]
            for k, (comb, nP, nQ) in enumerate(self.lib):
                for fills, fc in self.lib_fills(nP, nQ, 99):
                    out.append(((("L", k, fills),), 1 + fc))
            out.append(("OPEN", 1))
        else:
            out = [((t,), tc) for t, tc in self.toks if t != "Y"]
        out.sort(key=lambda z: z[1])
        return out

    def register(self, k, fn, size, term):
        """a term found by terminal completion becomes a pool entry (k = 1: P, k = 2: Q); returns (token, size)"""
        if k == 1:
            self.P.append(fn); self.Pc.append(size); self.terms.append(("P", len(self.P) - 1, term))
            return ("P", len(self.P) - 1), size
        self.Q.append(fn); self.Qc.append(size); self.terms.append(("Q", len(self.Q) - 1, term))
        return ("Q", len(self.Q) - 1), size

    def collect(self, prog, cost):
        """record a top-level solution; True when enough are collected"""
        e = self.expand(prog)
        if not uses_oracle(e) and self.accept_fn is not None and not self.accept_fn(prog):
            self.rejected += 1                   # overfit on policy-observable data: keep searching
            return False
        self.found.append((prog, cost))
        return len(self.found) >= self.want or not uses_oracle(e)

    def split(self, sv, ys, T, F, cap, depth):
        res = []
        for grp in (T, F):
            s0 = tuple(sv[i][:-1] for i in grp)
            saved_inputs = self.inputs
            self.inputs = tuple(saved_inputs[i] for i in grp)
            try:
                p, cst = self.solve_from(s0, [ys[i] for i in grp], cap, depth + 1)
            finally:
                self.inputs = saved_inputs
            if p is None:
                return None
            res.append((p, cst)); cap -= cst
        return res[0][0], res[1][0], res[0][1] + res[1][1]

    # ------------------------------------------------------------ library tokens
    def lib_fills(self, nP, nQ, room):
        """fills for a library combinator in cost order, cheapest first, within room (small product only)"""
        Ps = sorted(range(len(self.P)), key=lambda i: self.Pc[i])
        Qs = sorted(range(len(self.Q)), key=lambda j: self.Qc[j])
        if FLAGS.get("lib_combos"):
            # SR2: the K cheapest fill combinations in total, whatever the number of holes (uniform bound)
            K = FLAGS["lib_combos"]
            allc = []
            for fp in itertools.product(Ps[:K], repeat=nP):
                for fq in itertools.product(Qs[:K], repeat=nQ):
                    allc.append((sum(self.Pc[i] for i in fp) + sum(self.Qc[j] for j in fq), fp, fq))
            allc.sort(key=lambda z: z[0])
            return [((fp, fq), c) for c, fp, fq in allc[:K] if c < room]
        out = []
        for fp in itertools.product(Ps[:LIB_TOP], repeat=nP):
            for fq in itertools.product(Qs[:LIB_TOP], repeat=nQ):
                c = sum(self.Pc[i] for i in fp) + sum(self.Qc[j] for j in fq)
                if c < room:
                    out.append(((fp, fq), c))
        return out

    def expand(self, toks):
        out = []
        for t in toks:
            if type(t) is tuple and t[0] == "L":
                comb = self.lib[t[1]][0]
                fp, fq = t[2]
                out += list(relabel(comb, fp, fq))
            else:
                out.append(t)
        return tuple(out)


# ---------------------------------------------------------------- abstraction
def relabel(comb, fp, fq):
    """instantiate a combinator's holes with pool indices"""
    def go(prog):
        out = []
        for t in prog:
            if t in M.ATOMS or t == "Y":
                out.append(t)
            elif t[0] == "P":
                out.append(("P", fp[t[1]]))
            elif t[0] == "Q":
                out.append(("Q", fq[t[1]]))
            elif t[0] == "IF":
                out.append(("IF", go(t[1]), go(t[2])))
            else:
                out.append(("LOOP", go(t[1])))
        return tuple(out)
    return go(comb)


def uses_oracle(prog):
    for t in prog:
        if t == "Y":
            return True
        if type(t) is tuple and t[0] == "IF" and (uses_oracle(t[1]) or uses_oracle(t[2])):
            return True
        if type(t) is tuple and t[0] == "LOOP" and uses_oracle(t[1]):
            return True
    return False


def pieces(prog, acc=None):
    """the pool references (P/Q tokens) a program uses"""
    acc = set() if acc is None else acc
    for t in prog:
        if type(t) is tuple:
            if t[0] in ("P", "Q"):
                acc.add(t)
            elif t[0] == "IF":
                pieces(t[1], acc); pieces(t[2], acc)
            elif t[0] == "LOOP":
                pieces(t[1], acc)
    return acc


def abstract(prog):
    """concrete program -> (combinator with canonical holes, P fills, Q fills)"""
    fp, fq = [], []
    def go(p):
        out = []
        for t in p:
            if t in M.ATOMS or t == "Y":
                out.append(t)
            elif t[0] == "P":
                if t[1] not in fp:
                    fp.append(t[1])
                out.append(("P", fp.index(t[1])))
            elif t[0] == "Q":
                if t[1] not in fq:
                    fq.append(t[1])
                out.append(("Q", fq.index(t[1])))
            elif t[0] == "IF":
                out.append(("IF", go(t[1]), go(t[2])))
            else:
                out.append(("LOOP", go(t[1])))
        return tuple(out)
    return go(prog), fp, fq
