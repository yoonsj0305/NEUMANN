"""AR38: the AR37 bidirectional construction (upward value classes + downward requirements of values and intervals of
acquired orders) as an engine module: candidate generator only - the engine's existing verification decides.
Copied from l3ar37_downstream.bidir2 with the depths as parameters; laws are pure data (l3laws_data.LAWS)."""
import loop2
import l3s5_axiom as X, l3invgen as G, l3invgen2 as G2


def bidir2(xs, ys, laws, use_interval=True, k_up=2, d_down=2):
    cls = {}
    for t, s, v in X.enum_terms([("x", tuple(xs))], lambda t, i: X.ev_x(t, xs[i]), k_up, cap=150000):
        if any(a is None for a in v):
            continue
        cls.setdefault(v, t)
    vecs = list(cls.items())
    memo = {}

    def contains(atoms, val):
        for at in atoms:
            if at[0] == "v":
                if at[1] == val:
                    return True
            elif G2.leq(at[1], at[2], val) and G2.leq(at[1], val, at[3]):
                return True
        return False

    def match(req):
        for v, t in vecs:
            if all(contains(req[i], v[i]) for i in range(len(req))):
                return t
        return None

    def pre(law, op, side, a, y):
        """atoms for the unknown argument given one target value y"""
        if law["form"] == "set":
            return [("v", c) for c in G.candidates(law["gens"], op, side, a, y)]
        if not use_interval:
            return []
        iv = G2.interval_of(law, y if side == "u" else a, y)
        if iv is None or G._apply(op, side, a, iv[0]) != y or G._apply(op, side, a, iv[1]) != y:
            return []                         # the law describes a preimage only when y is reached: both ends checked forward
        return [("iv", law["order"], iv[0], iv[1])]

    def step(req, op, side, a_vec, law):
        nreq = []
        for i, atoms in enumerate(req):
            out = []
            for at in atoms:
                if at[0] != "v":
                    return None                       # no descent from an interval atom
                out += pre(law, op, side, None if a_vec is None else a_vec[i], at[1])
            if not out:
                return None
            nreq.append(tuple(sorted(set(out), key=repr)))
        return tuple(nreq)

    def down(req, d):
        key = (req, d)
        if key in memo:
            return memo[key]
        hit = match(req)
        if hit is not None or d == 0:
            memo[key] = hit; return hit
        res = None
        for f in loop2.UNARY:
            law = laws.get((f, "u"))
            if law is None:
                continue
            nreq = step(req, f, "u", None, law)
            if nreq:
                sub = down(nreq, d - 1)
                if sub is not None:
                    res = (f, sub); break
        if res is None:
            for g in loop2.BINARY:
                for side in ("right", "left"):
                    law = laws.get((g, side))
                    if law is None:
                        continue
                    for v, st in vecs:
                        nreq = step(req, g, side, v, law)
                        if nreq:
                            sub = down(nreq, d - 1)
                            if sub is not None:
                                res = (g, st, sub) if side == "right" else (g, sub, st); break
                    if res is not None:
                        break
                if res is not None:
                    break
        memo[key] = res
        return res

    return down(tuple((("v", y),) for y in ys), d_down)


