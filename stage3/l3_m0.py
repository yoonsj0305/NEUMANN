"""L3-SR0: the M0 stack machine (initial substrate S0) and its program enumerator.

M0 programs are pure data: a tuple of tokens. Token = "DUP" | "SWAP" | "OVER" | "DROP" | "EQ" | "BOTTOM"
| ("P", i) | ("Q", j) | ("IF", A, B) | ("LOOP", A), with A, B tuples of tokens.
A combinator is an M0 program that maps a one-value stack to a one-value stack; ("P", i) / ("Q", j) are holes filled
by one-/two-variable object programs. Nothing here knows about recursion, branching or fixed points as object-level
constructs (see L3_SR0_DEV_CONTRACT.md: every instruction mirrors a mechanism already in loop2.run / loop3.fix_eval).
"""
MAX_STEPS = 4096
MAX_DEPTH = 64
LOOP_CAP = 64
ATOMS = ("DUP", "SWAP", "OVER", "DROP", "EQ", "BOTTOM")
TRUE, FALSE = ("#b", True), ("#b", False)          # booleans are tagged so they never equal a domain value


class Halt(Exception):
    pass


ORACLE = [None]        # synthesis-time only: "Y" queries the phenomenon at a computed value (counted by the caller);
                       # a program containing "Y" is never a combinator (it is oracle-relative)


def _run(prog, st, P, Q, budget):
    for t in prog:
        budget[0] -= 1
        if budget[0] < 0 or len(st) > MAX_DEPTH:
            raise Halt
        if t == "DUP":
            st.append(st[-1])
        elif t == "SWAP":
            st[-1], st[-2] = st[-2], st[-1]
        elif t == "OVER":
            st.append(st[-2])
        elif t == "DROP":
            st.pop()
        elif t == "EQ":
            b, a = st.pop(), st.pop()
            if _isb(a) or _isb(b):
                raise Halt
            st.append(TRUE if a == b else FALSE)
        elif t == "BOTTOM":
            st.append(TRUE if len(st) == 1 else FALSE)
        elif t == "Y":
            v = st.pop()
            if _isb(v) or ORACLE[0] is None:
                raise Halt
            w = ORACLE[0](v)
            if w is None:
                raise Halt
            st.append(w)
        else:
            h = t[0]
            if h == "P":
                v = st.pop()
                if _isb(v):
                    raise Halt
                w = P[t[1]](v)
                if w is None:
                    raise Halt
                st.append(w)
            elif h == "Q":
                r, u = st.pop(), st.pop()
                if _isb(u) or _isb(r):
                    raise Halt
                w = Q[t[1]](u, r)
                if w is None:
                    raise Halt
                st.append(w)
            elif h == "IF":
                b = st.pop()
                if not _isb(b):
                    raise Halt
                _run(t[1] if b[1] else t[2], st, P, Q, budget)
            elif h == "LOOP":
                for _ in range(LOOP_CAP):
                    _run(t[1], st, P, Q, budget)
                    b = st.pop()
                    if not _isb(b):
                        raise Halt
                    if b[1]:
                        break
                else:
                    raise Halt


def _isb(v):
    return type(v) is tuple and len(v) == 2 and v[0] == "#b"


def run(prog, x, P, Q):
    """apply combinator prog to value x with hole bindings P (list of f(v)) and Q (list of f(u, r)); None on failure"""
    st = [x]
    try:
        _run(prog, st, P, Q, [MAX_STEPS])
    except (Halt, IndexError, TypeError, ValueError, ZeroDivisionError, OverflowError, RecursionError):
        return None
    if len(st) != 1 or _isb(st[0]):
        return None
    return st[0]


def size(prog):
    n = 0
    for t in prog:
        if t in ATOMS or t == "Y" or t[0] in ("P", "Q"):
            n += 1
        elif t[0] == "IF":
            n += 1 + size(t[1]) + size(t[2])
        else:
            n += 1 + size(t[1])
    return n


def holes(prog, acc=None):
    """hole tokens in pre-order of first occurrence"""
    acc = [] if acc is None else acc
    for t in prog:
        if t in ATOMS:
            continue
        if t[0] in ("P", "Q"):
            if t not in acc:
                acc.append(t)
        elif t[0] == "IF":
            holes(t[1], acc); holes(t[2], acc)
        else:
            holes(t[1], acc)
    return acc


def canonical(prog):
    """holes numbered 0, 1, ... per kind in order of first occurrence"""
    seen = {"P": 0, "Q": 0}
    for h in holes(prog):
        if h[1] != seen[h[0]]:
            return False
        seen[h[0]] += 1
    return True


# ---------------------------------------------------------------- enumeration with static stack typing
# abstract stack: (var, types) -- types: tuple of "v"/"b" for the explicitly known top; var: True when an unknown
# number (>= 0) of values lies beneath (after a LOOP that grows or shrinks the stack)
def _step(state, t):
    var, ty = state
    def need(k):
        return len(ty) >= k
    if t == "DUP":
        if not need(1) and not var:
            return None
        top = ty[-1] if need(1) else "v"
        return (var, ty + (top,)) if need(1) else (var, ty + ("v", "v"))
    if t == "SWAP":
        if need(2):
            return (var, ty[:-2] + (ty[-1], ty[-2]))
        return (var, ("v",) * 2 if not ty else ("v",) + ty) if var else None
    if t == "OVER":
        if need(2):
            return (var, ty + (ty[-2],))
        return (var, ("v",) * (2 - len(ty)) + ty + ("v",)) if var else None
    if t == "DROP":
        if need(1):
            return (var, ty[:-1])
        return state if var else None
    if t == "EQ":
        if need(2):
            if "b" in ty[-2:]:
                return None
            return (var, ty[:-2] + ("b",))
        if var and all(x == "v" for x in ty):
            return (var, ("b",))
        return None
    if t == "BOTTOM":
        return (var, ty + ("b",))
    if t[0] == "P":
        if need(1):
            return None if ty[-1] == "b" else (var, ty)
        return (var, ("v",)) if var else None
    if t[0] == "Q":
        if need(2):
            return None if "b" in ty[-2:] else (var, ty[:-2] + ("v",))
        if var and all(x == "v" for x in ty):
            return (var, ("v",))
        return None
    return None


def _merge(a, b):
    if a == b:
        return a
    if a[1] == b[1]:
        return (True, a[1])
    # different explicit tops: only all-value stacks can merge (into a variable all-value stack)
    if all(x == "v" for x in a[1] + b[1]):
        k = min(len(a[1]), len(b[1]))
        return (True, ("v",) * k)
    return None


def fragments(state, k, P_avail, Q_avail, memo):
    """all token tuples of size exactly k valid from abstract state -> list of (prog, end_state)"""
    key = (state, k, P_avail, Q_avail)
    if key in memo:
        return memo[key]
    out = []
    if k == 0:
        out = [((), state)]
    else:
        heads = list(ATOMS) + [("P", i) for i in range(P_avail)] + [("Q", j) for j in range(Q_avail)]
        for t in heads:
            s1 = _step(state, t)
            if s1 is None:
                continue
            for rest, s2 in fragments(s1, k - 1, P_avail, Q_avail, memo):
                out.append(((t,) + rest, s2))
        # IF: needs a bool on top
        if state[1] and state[1][-1] == "b":
            s0 = (state[0], state[1][:-1])
            for ka in range(0, k):
                for A, sa in fragments(s0, ka, P_avail, Q_avail, memo):
                    for kb in range(0, k - ka):
                        for B, sb in fragments(s0, kb, P_avail, Q_avail, memo):
                            if A == B:
                                continue
                            m = _merge(sa, sb)
                            if m is None:
                                continue
                            for rest, s2 in fragments(m, k - 1 - ka - kb, P_avail, Q_avail, memo):
                                out.append(((("IF", A, B),) + rest, s2))
        # LOOP: body must end with a bool on top; the stack below may grow or shrink by values only
        for ka in range(1, k):
            for A, sa in fragments(state, ka, P_avail, Q_avail, memo):
                if not sa[1] or sa[1][-1] != "b":
                    continue
                after = (sa[0], sa[1][:-1])
                if after == state:
                    s_end = state
                elif all(x == "v" for x in after[1] + state[1]):
                    s_end = (True, ("v",) * min(len(after[1]), len(state[1])))
                else:
                    continue
                for rest, s2 in fragments(s_end, k - 1 - ka, P_avail, Q_avail, memo):
                    out.append(((("LOOP", A),) + rest, s2))
    memo[key] = out
    return out


def combinators(max_size, P_avail=3, Q_avail=1):
    """canonical, statically well-typed M0 programs [v] -> [v] with >= 1 hole, by size"""
    memo = {}
    start = (False, ("v",))
    for k in range(1, max_size + 1):
        for prog, end in fragments(start, k, P_avail, Q_avail, memo):
            if end[1] not in (("v",),) or not holes(prog) or not canonical(prog):
                continue
            yield k, prog


# ---------------------------------------------------------------- meta-level observational equivalence
# The same principle as the object-level enumerator: keep one fragment per behaviour. Behaviour = result stacks on
# sampled concrete contexts (stacks consistent with the abstract state) under sampled hole bindings. Hole bindings are
# random finite functions (parametricity: an M0 program only moves values, compares them and applies holes, so its
# behaviour is determined by equality structure, which random tables exercise). Unsound only by sampling (recorded).
import random as _random

U = 7
N_BIND = 10
N_CTX = 6


def _bindings(seed=0):
    r = _random.Random(seed)
    out = []
    for b in range(N_BIND):
        P = []
        for i in range(4):
            fixed = r.random() < 0.5          # half the tables have many fixed points (lets loops terminate)
            tab = [v if (fixed and r.random() < 0.5) else r.randrange(U) for v in range(U)]
            P.append(tab)
        Q = [[[r.randrange(U) for _ in range(U)] for _ in range(U)] for _ in range(2)]
        out.append(([(lambda t: (lambda v: t[v]))(t) for t in P], [(lambda t: (lambda u, w: t[u][w]))(t) for t in Q]))
    return out


BIND = _bindings()


def _contexts(state, seed):
    r = _random.Random(hash((state, seed)) & 0xffffffff)
    var, ty = state
    out = []
    for c in range(N_CTX):
        below = [r.randrange(U) for _ in range(r.randrange(3))] if var else []
        top = [r.randrange(U) if t == "v" else (TRUE if r.random() < 0.5 else FALSE) for t in ty]
        out.append(below + top)
    return out


def fsig(prog, state):
    out = []
    for c in _contexts(state, 1):
        for P, Q in BIND:
            st = list(c)
            try:
                _run(prog, st, P, Q, [MAX_STEPS])
                out.append(tuple(st))
            except (Halt, IndexError, TypeError):
                out.append(None)
    return tuple(out)


def fragments_oe(state, k, P_avail, Q_avail, memo):
    """as fragments(), but one representative per behaviour at every (state, size); built only from representatives"""
    key = (state, k, P_avail, Q_avail)
    if key in memo:
        return memo[key]
    cand = []
    if k == 0:
        memo[key] = [((), state)]
        return memo[key]
    heads = list(ATOMS) + [("P", i) for i in range(P_avail)] + [("Q", j) for j in range(Q_avail)]
    for t in heads:
        s1 = _step(state, t)
        if s1 is None:
            continue
        for rest, s2 in fragments_oe(s1, k - 1, P_avail, Q_avail, memo):
            cand.append(((t,) + rest, s2))
    if state[1] and state[1][-1] == "b":
        s0 = (state[0], state[1][:-1])
        for ka in range(0, k):
            for A, sa in fragments_oe(s0, ka, P_avail, Q_avail, memo):
                for kb in range(0, k - ka):
                    for B, sb in fragments_oe(s0, kb, P_avail, Q_avail, memo):
                        if A == B:
                            continue
                        m = _merge(sa, sb)
                        if m is None:
                            continue
                        for rest, s2 in fragments_oe(m, k - 1 - ka - kb, P_avail, Q_avail, memo):
                            cand.append(((("IF", A, B),) + rest, s2))
    for ka in range(1, k):
        for A, sa in fragments_oe(state, ka, P_avail, Q_avail, memo):
            if not sa[1] or sa[1][-1] != "b":
                continue
            after = (sa[0], sa[1][:-1])
            if after == state:
                s_end = state
            elif all(x == "v" for x in after[1] + state[1]):
                s_end = (True, ("v",) * min(len(after[1]), len(state[1])))
            else:
                continue
            for rest, s2 in fragments_oe(s_end, k - 1 - ka, P_avail, Q_avail, memo):
                cand.append(((("LOOP", A),) + rest, s2))
    seen = memo.setdefault(("seen", state, P_avail, Q_avail), set())
    out = []
    for prog, s2 in cand:
        sg = (s2, fsig(prog, state))
        if sg in seen:
            continue
        seen.add(sg)
        out.append((prog, s2))
    memo[key] = out
    return out


def combinators_oe(max_size, P_avail=3, Q_avail=1, memo=None):
    memo = {} if memo is None else memo
    start = (False, ("v",))
    for k in range(1, max_size + 1):
        for prog, end in fragments_oe(start, k, P_avail, Q_avail, memo):
            if end[1] != ("v",) or not holes(prog) or not canonical(prog):
                continue
            yield k, prog
