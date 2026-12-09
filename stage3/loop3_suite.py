"""LOOP-3 structural problem suite (design chat 2026-12-08).

Principles (fixed before any method work):
  * The substrate is a generic, textbook operator basis per domain -- not invariants, not solvers.
      rel  (graphs / state transitions): Tarski's relation algebra on a finite carrier {0..n-1}:
           converse, complement, identity (unary); union, intersection, composition (binary).
      list (strings / lists): the LOOP-2 list basis (13 unary, cat, interleave) over symbols 0..3.
      nat  (arithmetic): inc dec dbl half sq (unary); add sub(monus) mul div mod max min (binary). No constants:
           a constant has to be built from x (e.g. inc(sub(x,x)) = 1).
    plus one generic higher-order construct available to everyone: fix(g) = iterate g from the input until the value
    stops changing (at most 64 steps; otherwise undefined). Which g to iterate is never given.
  * Families are textbook notions with Python reference implementations, written independently of the solver's
    language. Some are deliberately inexpressible in the substrate (they mark the frontier); nobody is told which.
  * Sealed split: a family is dev or eval by sha256(<suite freeze commit>:<family>). Only dev families may be used to
    design methods. Eval instances are drawn from seeds fixed by the later LOOP-3 freeze commit.
  * Ranges: train small, test larger, valid larger still (used for acceptance), final largest (never seen).
"""
import hashlib, math, random

# ---------------------------------------------------------------- relation domain
# Representation (2026-12-09, semantics-preserving change allowed by the design chat for memory safety): a relation on
# {0..n-1} is (n, mask) with bit i*n+j set iff (i, j) is an edge. This is a bijection with the frozen (n, frozenset)
# form: same instances (identical random draw order), same equalities; verified against the frozen implementation
# (loop3_rel_equiv.py). It replaces dozens of tuple objects per value by one integer.
def R(n, edges):
    m = 0
    for i, j in edges:
        m |= 1 << (i * n + j)
    return (n, m)


def edges(r):
    n, m = r
    out = []
    while m:
        b = m & -m
        k = b.bit_length() - 1
        out.append(divmod(k, n))
        m ^= b
    return out


def _full(n):
    return (1 << (n * n)) - 1


def _conv(r):
    n, m = r
    t = 0
    while m:
        b = m & -m
        k = b.bit_length() - 1
        i, j = divmod(k, n)
        t |= 1 << (j * n + i)
        m ^= b
    return (n, t)


def _comp(r):
    n, m = r
    return (n, _full(n) ^ m)


def _ident(r):
    n, _ = r
    return (n, sum(1 << (i * n + i) for i in range(n)))


def _union(a, b):
    if a[0] != b[0]:
        return None
    return (a[0], a[1] | b[1])


def _inter(a, b):
    if a[0] != b[0]:
        return None
    return (a[0], a[1] & b[1])


def _compose(a, b):
    if a[0] != b[0]:
        return None
    n = a[0]
    row = (1 << n) - 1
    brows = [(b[1] >> (j * n)) & row for j in range(n)]
    out = 0
    for i in range(n):
        ai = (a[1] >> (i * n)) & row
        acc = 0
        while ai:
            lb = ai & -ai
            acc |= brows[lb.bit_length() - 1]
            ai ^= lb
        out |= acc << (i * n)
    return (n, out)


def _universe_rel(maxn=3):
    return [(n, mask) for n in range(1, maxn + 1) for mask in range(1 << (n * n))]


def _rand_rel(r, lo, hi, dens=None):
    n = r.randint(lo, hi)
    d = dens if dens is not None else r.choice([0.15, 0.25, 0.35])
    m = 0
    for i in range(n):
        for j in range(n):
            if r.random() < d:
                m |= 1 << (i * n + j)
    return (n, m)


REL = {
    "U": {"conv": _conv, "comp": _comp, "ident": _ident},
    "B": {"union": _union, "inter": _inter, "compose": _compose},
    "big": lambda v: v[0] > 40,
    "bad_out": lambda v: False,
    "inp": {"train": lambda r: _rand_rel(r, 3, 4), "test": lambda r: _rand_rel(r, 5, 7),
            "valid": lambda r: _rand_rel(r, 8, 9), "final": lambda r: _rand_rel(r, 11, 14),
            "probe": lambda r: _rand_rel(r, 2, 9)},
}

# ---------------------------------------------------------------- natural-number domain
NAT = {
    "U": {"inc": lambda n: n + 1, "dec": lambda n: max(0, n - 1), "dbl": lambda n: 2 * n, "half": lambda n: n // 2,
          "sq": lambda n: n * n},
    "B": {"add": lambda a, b: a + b, "sub": lambda a, b: max(0, a - b), "mul": lambda a, b: a * b,
          "div": lambda a, b: a // b if b else None, "mod": lambda a, b: a % b if b else None, "max": max, "min": min},
    "big": lambda v: v is None or v > 10 ** 15,
    "bad_out": lambda v: False,
    "inp": {"train": lambda r: r.randrange(0, 21), "test": lambda r: r.randrange(21, 201),
            "valid": lambda r: r.randrange(201, 1001), "final": lambda r: r.randrange(1001, 10 ** 6),
            "probe": lambda r: r.choice([r.randrange(0, 40), r.randrange(40, 10 ** 5)])},
}


# ---------------------------------------------------------------- families (reference implementations)
def _tc(r):
    cur = r
    while True:
        nxt = _union(cur, _compose(cur, cur))
        if nxt == cur:
            return cur
        cur = nxt


def _sym(r):
    return _union(r, _conv(r))


FAMILIES = {
    "rel": {
        "converse": _conv,
        "complement": _comp,
        "symmetric_closure": _sym,
        "symmetric_part": lambda r: _inter(r, _conv(r)),
        "asymmetric_part": lambda r: _inter(r, _comp(_conv(r))),
        "reflexive_closure": lambda r: _union(r, _ident(r)),
        "irreflexive_part": lambda r: _inter(r, _comp(_ident(r))),
        "two_step": lambda r: _compose(r, r),
        "upto_two_steps": lambda r: _union(r, _compose(r, r)),
        "new_in_two_steps": lambda r: _inter(_compose(r, r), _comp(r)),
        "three_step": lambda r: _compose(r, _compose(r, r)),
        "siblings": lambda r: _inter(_compose(_conv(r), r), _comp(_ident(r))),
        "co_parents": lambda r: _inter(_compose(r, _conv(r)), _comp(_ident(r))),
        "transitive_closure": _tc,
        "reflexive_transitive_closure": lambda r: _union(_tc(r), _ident(r)),
        "equivalence_closure": lambda r: _union(_tc(_sym(r)), _ident(r)),
        "mutual_reachability": lambda r: _inter(_tc(r), _conv(_tc(r))),
        "cycle_edges": lambda r: _inter(r, _conv(_tc(r))),
        "unreachable": lambda r: _comp(_union(_tc(r), _ident(r))),
        "strong_component_equivalence": lambda r: _union(_inter(_tc(r), _conv(_tc(r))), _ident(r)),
        "redundant_edges_removed": lambda r: _inter(r, _comp(_compose(r, _tc(r)))),
        "common_descendant": lambda r: _compose(_tc(r), _conv(_tc(r))),
    },
    "list": {
        "palindrome": lambda a: a + a[::-1],
        "mirror": lambda a: a[::-1] + a,
        "descending_sort": lambda a: tuple(sorted(a, reverse=True)),
        "rotate_two": lambda a: a[2:] + a[:2] if len(a) > 1 else a,
        "sorted_support": lambda a: tuple(sorted(set(a))),
        "each_twice": lambda a: tuple(t for t in a for _ in (0, 1)),
        "every_other_from_end": lambda a: a[::-1][::2],
        "interleave_with_reverse": lambda a: tuple(t for p in zip(a, a[::-1]) for t in p),
        "shift_values_two": lambda a: tuple((t + 2) % 4 for t in a),
        "first_and_last": lambda a: a[:1] + a[-1:],
        "drop_ends": lambda a: a[1:-1],
        "collapse_runs": lambda a: tuple(t for i, t in enumerate(a) if i == 0 or a[i - 1] != t),
        "complement_values": lambda a: tuple(3 - t for t in a),
        "swap_halves": lambda a: a[len(a) // 2:] + a[:len(a) // 2],
        "count_mod4": lambda a: (len(a) % 4,),
    },
    "nat": {
        "triangular": lambda n: n * (n + 1) // 2,
        "square_plus_one": lambda n: n * n + 1,
        "mod_three": lambda n: n % 3,
        "div_three": lambda n: n // 3,
        "round_down_four": lambda n: n - n % 4,
        "next_multiple_five": lambda n: -(-n // 5) * 5,
        "collatz_step": lambda n: n // 2 if n % 2 == 0 else 3 * n + 1,
        "distance_to_ten": lambda n: abs(n - 10),
        "clamp_seven": lambda n: min(n, 7),
        "sum_of_squares": lambda n: n * (n + 1) * (2 * n + 1) // 6,
        "parity_flip": lambda n: n ^ 1,
        "double_plus_three": lambda n: 2 * n + 3,
        "popcount": lambda n: bin(n).count("1"),
        "odd_part": lambda n: n // (n & -n) if n else 0,
        "digital_root": lambda n: 0 if n == 0 else 1 + (n - 1) % 9,
    },
}


def split(dom, fam, commit):
    h = hashlib.sha256(f"{commit}:{dom}:{fam}".encode()).digest()
    return "eval" if h[0] & 1 else "dev"


def families(dom, which, commit):
    return [f for f in FAMILIES[dom] if split(dom, f, commit) == which]


def make_task(dom_spec, ref, seed):
    r = random.Random(seed)
    t = {}
    for part, n in (("train", 8), ("test", 20), ("valid", 20), ("final", 20)):
        xs, tries = [], 0
        while len(xs) < n and tries < 2000:
            tries += 1
            x = dom_spec["inp"][part](r)
            if part == "train" and x in xs:
                continue
            try:
                y = ref(x)
            except Exception:
                continue
            if y is None:
                continue
            xs.append((x, y))
        t[part] = xs
    return t


DOMAINS = {"rel": REL, "nat": NAT}
UNIVERSE = {"rel": lambda: _universe_rel(3), "nat": lambda: list(range(4096))}
