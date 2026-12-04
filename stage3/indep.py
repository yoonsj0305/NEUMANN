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


def make_rep(seed_text, n_per=8):
    """representation family (2026-12-04): A orientation (most significant digit first on input and/or output),
    B base change (binary <-> decimal), C digit folds (a function of the digit sum / popcount).
    A third of B and C are the bare change (identity), so a run can invent the change and reuse it."""
    import chain2 as C
    seed = int(hashlib.sha256(("rep:" + seed_text).encode()).hexdigest(), 16)
    r = random.Random(seed)
    tasks, desc = {}, {}
    def rng_for(base, kind):
        if kind == "fold":
            return ((1, 4), (5, 6), [(10, 20), (40, 60)]) if base == 10 else ((1, 6), (7, 9), [(12, 20), (30, 50)])
        return ((1, 2), (2, 3), [(4, 5), (6, 8)]) if base == 10 else ((1, 4), (5, 7), [(8, 14), (20, 30)])
    made = {"A": 0, "B": 0, "C": 0}
    while min(made.values()) < n_per:
        fam = r.choice([f for f in made if made[f] < n_per])
        if fam == "A":
            k = r.choice([1, 2]); base = r.choice([2, 10])
            t = _poly(r, k, 3, 4 if base == 10 else 6)
            fn = (lambda t_: (lambda *v: _ev(t_, v)))(t)
            im, om = r.choice([(True, True), (False, True), (True, False)])
            gen = C.t_rep(base, base, k, fn, im, om, r.choice("+*"))
            d = f"A b{base} {'M' if im else 'L'}->{'M' if om else 'L'} {_show(t)}"
            fit, sel, ood = rng_for(base, "poly")
        elif fam == "B":
            k = 1 if r.random() < 0.5 else 2
            ib = r.choice([2, 10]); ob = 12 - ib
            if k == 1 and r.random() < 0.35:
                t = ("v", 0)
            else:
                t = _poly(r, k, 2, 3)
            fn = (lambda t_: (lambda *v: _ev(t_, v)))(t)
            gen = C.t_rep(ib, ob, k, fn, False, False, r.choice("+*"))
            d = f"B {ib}->{ob} {_show(t)}"
            fit, sel, ood = rng_for(ib, "poly") if ib == 10 else ((1, 6), (7, 9), [(12, 16), (20, 30)])
        else:
            base = r.choice([2, 10])
            g = r.choice(["s", "s", "s*s", "s+s", "s*s+s"])
            gf = {"s": lambda s: s, "s*s": lambda s: s * s, "s+s": lambda s: s + s, "s*s+s": lambda s: s * s + s}[g]
            def ds(a, b_=base):
                t_ = 0
                while a:
                    t_ += a % b_; a //= b_
                return t_
            fn = (lambda gf_, ds_: (lambda a: gf_(ds_(a))))(gf, ds)
            gen = C.t_rep(base, base, 1, fn)
            d = f"C b{base} {g} with s = digit sum"
            fit, sel, ood = rng_for(base, "fold")
        if d in desc.values():
            continue
        name = f"rind_{fam}{made[fam]}"
        tasks[name], desc[name] = (gen, fit, sel, ood), d
        made[fam] += 1
    return tasks, desc
