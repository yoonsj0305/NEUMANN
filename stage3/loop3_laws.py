"""Law discovery (dev prototype): equations t(x, y) = y that hold on every training pair and fail on decoy pairs
(x_j with another example's y). Laws are OBSERVED hypotheses: universally quantified, checkable on fresh unlabeled
inputs without answers."""
import random
import loop2
from loop2 import safe


def terms2(vocab_u, inv, k):
    """two-variable terms over leaves x and y, size <= k (as programs over a pair; leaves are 'x' and 'y')"""
    by = {0: ["x", "y"]}
    out = []
    for s in range(1, k + 1):
        cur = []
        for op in vocab_u:
            for p in by[s - 1]:
                cur.append((op[0], op[1], p) if isinstance(op, tuple) else (op, p))
        for op in loop2.BINARY:
            for s1 in range(0, s):
                for p in by[s1]:
                    for q in by[s - 1 - s1]:
                        cur.append((op, p, q))
        by[s] = cur
        out += cur
    return out


def ev2(t, x, y, inv):
    if t == "x":
        return x
    if t == "y":
        return y
    if t[0] == "I":
        a = ev2(t[2], x, y, inv)
        return None if a is None else safe(inv[t[1]], a, inv)
    if t[0] == "H":
        return None
    try:
        if len(t) == 2:
            a = ev2(t[1], x, y, inv)
            if a is None:
                return None
            if isinstance(t[0], str) and t[0] in loop2.UNARY:
                w = loop2.UNARY[t[0]](a)
            else:
                return None
        else:
            a, b = ev2(t[1], x, y, inv), ev2(t[2], x, y, inv)
            if a is None or b is None:
                return None
            w = loop2.BINARY[t[0]](a, b)
    except Exception:
        return None
    if w is None or loop2.DOM["big"](w):
        return None
    return w


def uses_y(t):
    if t == "y":
        return True
    if t == "x":
        return False
    return any(uses_y(c) for c in (t[2:] if t[0] in ("I", "H") else t[1:]))


def discover_laws(pairs, vocab_u, inv, k=3, min_decoy=0.5):
    decoys = [(pairs[i][0], pairs[j][1]) for i in range(len(pairs)) for j in range(len(pairs)) if i != j]
    laws, seen = [], set()
    for t in terms2(vocab_u, inv, k):
        if not uses_y(t):
            continue
        if not all(ev2(t, x, y, inv) == y for x, y in pairs):
            continue
        fails = sum(1 for x, y in decoys if ev2(t, x, y, inv) != y)
        if fails < min_decoy * len(decoys):
            continue
        sig = tuple(ev2(t, x, y, inv) == y for x, y in decoys)
        if sig in seen:                       # same discriminating behaviour as a smaller law already kept
            continue
        seen.add(sig)
        laws.append(t)
    return laws


def refutes(laws, prog, inputs, inv):
    """first law violated by (u, prog(u)) on fresh unlabeled inputs, or None"""
    for u in inputs:
        v = safe(prog, u, inv)
        if v is None:
            return ("undefined", u)
        for t in laws:
            if ev2(t, u, v, inv) != v:
                return (t, u)
    return None
