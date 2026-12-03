"""Independent, unpublished tasks by commit-reveal (2026-12-03).

The task family is fixed here, before the engine is frozen. The concrete tasks are drawn with a seed derived from the
hash of the commit that freezes the engine, so nobody (including the developer) sees them before that commit exists.
Family: random polynomials over the inputs (decimal and binary numerals, least significant digit first) and random
concatenations of inputs and reversed inputs (digit strings). Nothing here refers to the library.
"""
import hashlib
import random


def _poly(r, k, max_ops, max_deg):
    while True:
        n_ops = r.randint(1, max_ops)
        terms = [("v", r.randrange(k)) for _ in range(n_ops + 1)]
        while len(terms) > 1:
            i = r.randrange(len(terms) - 1)
            op = r.choice("+**")                 # multiplication twice as likely: genuinely new compositions
            terms[i:i + 2] = [(op, terms[i], terms[i + 1])]
        t = terms[0]
        used = set(); deg = _deg(t, used)
        if len(used) == k and 2 <= deg <= max_deg:
            return t


def _deg(t, used):
    if t[0] == "v":
        used.add(t[1]); return 1
    a, b = _deg(t[1], used), _deg(t[2], used)
    return a + b if t[0] == "*" else max(a, b)


def _ev(t, v):
    if t[0] == "v":
        return v[t[1]]
    a, b = _ev(t[1], v), _ev(t[2], v)
    return a * b if t[0] == "*" else a + b


def _show(t):
    if t[0] == "v":
        return "abcd"[t[1]]
    return f"({_show(t[1])}{t[0]}{_show(t[2])})"


def _strfn(r, k):
    while True:
        n = r.randint(2, 4)
        terms = [(r.randrange(k), r.random() < 0.4) for _ in range(n)]
        if {i for i, _ in terms} == set(range(k)):
            break
    outer = r.random() < 0.2
    def fn(*segs):
        out = []
        for i, rv in terms:
            out += segs[i][::-1] if rv else segs[i]
        return out[::-1] if outer else out
    name = "".join(("r" if rv else "") + "xyz"[i] for i, rv in terms)
    return fn, ("R(" + name + ")" if outer else name)


def make(seed_text, n_per=8):
    """-> {name: (generator, fit range, select range, OOD bins)}, {name: description}"""
    import chain2 as C
    seed = int(hashlib.sha256(("indep:" + seed_text).encode()).hexdigest(), 16)
    r = random.Random(seed)
    tasks, desc = {}, {}
    for fam in ("dec", "bin", "str"):
        made = 0
        while made < n_per:
            k = r.choice([1, 2, 2, 3])
            if fam == "str":
                fn, d = _strfn(r, k)
                gen = C.t_str(fn) if k == 1 else C.t_strk(k, fn)
                spec = (gen, (1, 5), (6, 9), [(20, 40), (80, 120)])
            else:
                base = 10 if fam == "dec" else 2
                t = _poly(r, k, 4, 4 if base == 10 else 6)
                d = _show(t)
                fn = (lambda t_: (lambda *v: _ev(t_, v)))(t)
                ops = "".join(r.choice("+*") for _ in range(k - 1))          # separators carry no meaning
                gen = C.t_fn(base, ops, fn)
                spec = (gen, (1, 2), (2, 3), [(4, 5), (6, 8)]) if base == 10 else (gen, (1, 4), (5, 7), [(8, 14), (20, 30)])
            name = f"ind_{fam}{made}"
            if d in desc.values():
                continue
            tasks[name], desc[name] = spec, d
            made += 1
    return tasks, desc
