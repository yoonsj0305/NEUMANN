"""AR28: carrier-permutation equivariance for rel (pure functions, no state).
A rel value is (n, bits), bit i*n+j = pair (i, j). The base language (conv, comp, ident, union, inter, compose) and every
term, fixpoint and concept built from equivariant parts satisfy f(pi x) = pi f(x) for every permutation pi of the carrier.
violation(evidence): an observation that no equivariant function can produce:
  (a) stabiliser: pi x = x but pi y != y (one observation suffices, no query);
  (b) pair: x' = pi x but y' != pi y (two observations)."""
import itertools


def perm(v, p):
    n, m = v
    out = 0
    for i in range(n):
        for j in range(n):
            if m >> (i * n + j) & 1:
                out |= 1 << (p[i] * n + p[j])
    return (n, out)


def _isrel(v):
    return isinstance(v, tuple) and len(v) == 2 and isinstance(v[0], int) and isinstance(v[1], int) and 1 <= v[0] <= 6


def violation(evidence, max_n=4):
    """first witness (kind, x, y, pi[, x2, y2]) or None; checks n <= max_n exhaustively over permutations"""
    ev = [(x, y) for x, y in evidence if _isrel(x) and _isrel(y) and x[0] == y[0] and x[0] <= max_n]
    for x, y in ev:
        for p in itertools.permutations(range(x[0])):
            if perm(x, p) == x and perm(y, p) != y:
                return ("stabiliser", x, y, p)
    seen = {}
    for x, y in ev:
        seen.setdefault(x[0], []).append((x, y))
    for n, lst in seen.items():
        idx = {x: y for x, y in lst}
        for x, y in lst:
            for p in itertools.permutations(range(n)):
                x2 = perm(x, p)
                if x2 in idx and idx[x2] != perm(y, p):
                    return ("pair", x, y, p, x2, idx[x2])
    return None


def symmetry_group(evidence, n):
    """permutations of n points under which every observation at size n is equivariant (the target's observed symmetry)"""
    ev = [(x, y) for x, y in evidence if _isrel(x) and _isrel(y) and x[0] == n]
    idx = {x: y for x, y in ev}
    G = []
    for p in itertools.permutations(range(n)):
        if all(perm(y, p) == idx[perm(x, p)] for x, y in ev if perm(x, p) in idx) and \
           all(perm(y, p) == y for x, y in ev if perm(x, p) == x):
            G.append(p)
    return G


def equivariant_exhaustive(f, n_max=3):
    """True iff f(pi x) = pi f(x) for every x with n <= n_max and every pi (a proof on that finite domain)"""
    for n in range(1, n_max + 1):
        for m in range(1 << (n * n)):
            x = (n, m)
            try:
                y = f(x)
            except Exception:
                y = None
            for p in itertools.permutations(range(n)):
                try:
                    y2 = f(perm(x, p))
                except Exception:
                    y2 = None
                if (y is None) != (y2 is None) or (y is not None and y2 != perm(y, p)):
                    return False
    return True


def violation_incremental(old, new, max_n=4):
    """AR31: the witness search restricted to what new observations can add: stabiliser checks on the new ones and pair
    checks between each new observation and every observation (old and new). old has been checked before (no witness)."""
    ok = lambda xy: _isrel(xy[0]) and _isrel(xy[1]) and xy[0][0] == xy[1][0] and xy[0][0] <= max_n
    old = [o for o in old if ok(o)]; new = [o for o in new if ok(o)]
    for x, y in new:
        for p in itertools.permutations(range(x[0])):
            if perm(x, p) == x and perm(y, p) != y:
                return ("stabiliser", x, y, p)
    idx = {}
    for x, y in old + new:
        idx[x] = y
    for x, y in new:
        for p in itertools.permutations(range(x[0])):
            x2 = perm(x, p)
            if x2 in idx and idx[x2] != perm(y, p):
                return ("pair", x, y, p, x2, idx[x2])
    return None
