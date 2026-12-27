"""AR33: bidirectional construction in the semantic space (no per-operation code, no new solver state).
Upward: the existing semantic space - r-free terms of u enumerated once, one class per value vector on the observations
(X.enum_terms keeps the smallest term of each class). Downward: a requirement = one admissible-value set per observation
for the subterm still to build; through an operation it is carried by the operation's own tabulated graph (l3pre) with the
other argument taken from an upward class. Requirements are states: identical (requirement, remaining size) pairs are
expanded once. At the leaf r the requirement becomes a joint constraint on the one unknown c (intersection over the
observations). The leaf u or an upward class closes a branch when its value vector lies in the requirement.
Scope: terms with one occurrence of r (repeated occurrences are not represented by a per-position set; they would need a
relation between positions and are reported, not solved). Exact inside the verified range only."""
import l3s5_axiom as X, l3pre as P

CAP = 4096


def upward(xs, kmax):
    """value-vector classes of r-free terms of u up to kmax operations: {vector: (term, size)}"""
    cls = {}
    for t, s, v in X.enum_terms([("x", tuple(xs))], lambda t, i: X.ev_x(t, xs[i]), kmax, cap=20000):
        if any(a is None for a in v):
            continue
        if v not in cls:
            cls[v] = (t, s)
    return cls


def constants_for(K, xs, ys, kmax=3):
    """{c: smallest term t(u, r) with t(x_i, c) = y_i for all i} via bidirectional search; plus statistics"""
    import loop2
    cls = upward(xs, kmax - 1)
    by_size = {}
    for v, (t, s) in cls.items():
        by_size.setdefault(s, []).append((v, t))
    memo = {}
    st = {"states": 0, "classes": len(cls), "capped": 0}

    def down(req, b):
        """list of (term with r, frozenset of c) for a subterm with at most b operations meeting req"""
        key = (req, b)
        if key in memo:
            return memo[key]
        st["states"] += 1
        out = []
        C = None
        for S in req:
            C = S if C is None else (C & S)
            if not C:
                break
        if C:
            out.append(("r", frozenset(C)))
        if b >= 1:
            for f in loop2.UNARY:
                nreq = []
                for S in req:
                    acc = set()
                    for y in S:
                        acc.update(K.pre_unary(f, y))
                        if len(acc) > CAP:
                            break
                    if not acc:
                        nreq = None; break
                    if len(acc) > CAP:
                        st["capped"] += 1; nreq = None; break
                    nreq.append(frozenset(acc))
                if nreq:
                    out += [((f, t), C2) for t, C2 in down(tuple(nreq), b - 1)]
            for g in loop2.BINARY:
                for ssz in range(0, b):
                    for v, side in by_size.get(ssz, []):
                        for right in (True, False):              # r-part on the right of g(side, .) or the left of g(., side)
                            nreq = []
                            for i, S in enumerate(req):
                                acc = set()
                                for y in S:
                                    acc.update(K.pre_binary(g, v[i], right, y))
                                    if len(acc) > CAP:
                                        break
                                if not acc or len(acc) > CAP:
                                    nreq = None; break
                                nreq.append(frozenset(acc))
                            if nreq:
                                for t, C2 in down(tuple(nreq), b - 1 - ssz):
                                    out.append(((g, side, t) if right else (g, t, side), C2))
        memo[key] = out
        return out

    req0 = tuple(frozenset([y]) if y in K.Uset else frozenset() for y in ys)
    res = {}
    if all(req0):
        for t, C in down(req0, kmax):
            for c in C:
                if c not in res or X.size(t) < X.size(res[c]) if hasattr(X, "size") else c not in res:
                    res[c] = t
    return res, st
