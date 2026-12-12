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


def _rand_mealy(r):
    """a random minimal Mealy machine: 2-6 hidden states, 2-4 input symbols, 2-3 output symbols"""
    while True:
        Q = r.randint(2, 6); A = [str(i) for i in range(r.choice([2, 3, 4]))]; O = [str(i) for i in range(r.choice([2, 3]))]
        d = {(s, a): r.randrange(Q) for s in range(Q) for a in A}
        l = {(s, a): r.choice(O) for s in range(Q) for a in A}
        # reachable states
        seen, st = {0}, [0]
        while st:
            s = st.pop()
            for a in A:
                if d[(s, a)] not in seen:
                    seen.add(d[(s, a)]); st.append(d[(s, a)])
        # minimise (Moore partition refinement on output rows), count classes
        part = {s: tuple(l[(s, a)] for a in A) for s in seen}
        while True:
            new = {s: (part[s],) + tuple(part[d[(s, a)]] for a in A) for s in seen}
            ids = {v: i for i, v in enumerate(sorted(set(new.values()), key=repr))}
            new = {s: ids[v] for s, v in new.items()}
            if len(set(new.values())) == len(set(part.values())):
                break
            part = new
        nmin = len(set(part.values()))
        if nmin >= 2:
            return Q, nmin, A, O, d, l


TYPES_FSM = ("P", "RI", "CA", "CB")
MACHINES = {}            # task name -> (inputs, delta, lambda, type): the ground truth, for equivalence proofs only


def make_fsm(seed_text, n_per=6):
    """hidden-state family (2026-12-04): the output depends on a hidden state that nobody names. Types: P (machine),
    R (output reversed), I (machine reads the input from the right), RI (both)."""
    import chain2 as C
    seed = int(hashlib.sha256(("fsm:" + seed_text).encode()).hexdigest(), 16)
    r = random.Random(seed)
    tasks, desc = {}, {}
    for typ in TYPES_FSM:
        for i in range(n_per):
            Q, nmin, A, O, d, l = _rand_mealy(r)
            def make_gen(A=A, d=d, l=l, typ=typ):
                def run(x):
                    s, o = 0, []
                    for a in x:
                        o.append(l[(s, a)]); s = d[(s, a)]
                    return o
                def g(rr, lo, hi):
                    x = [rr.choice(A) for _ in range(rr.randint(lo, hi))]
                    xin = x[::-1] if "I" in typ else x
                    y = run(xin)
                    if "R" in typ:
                        y = y[::-1]
                    if typ == "CA":            # concept output, then the input itself
                        y = y + x
                    if typ == "CB":            # the input, then the concept output reversed
                        y = x + y[::-1]
                    return ["<bos>"] + x + ["="], y
                return g
            name = f"fsm_{typ}{i}"
            MACHINES[name] = (A, d, l, typ)
            tasks[name] = (make_gen(), (1, 8), (9, 10), [(30, 60), (100, 200)])
            desc[name] = f"{typ} hidden states {nmin} (of {Q}), inputs {len(A)}, outputs {len(O)}"
    return tasks, desc


WRAP_OUT = ("R", "A", "B", "S")      # output wrappers: reverse; append x; prepend x; append reversed x


def make_wrap(seed_text, n_per=12, k=2):
    """compositional depth family (2026-12-07, META-0): a hidden Mealy machine whose output passes through k wrappers
    (optionally one input reversal "I" counts as one of them). Each wrapper alone is a known fsm variant (I, R, CA, CB);
    depth k needs k view steps to undo. Words never contain a wrapper next to its own inverse (RR) twice in a row."""
    seed = int(hashlib.sha256((f"wrap{k}:" + seed_text).encode()).hexdigest(), 16)
    r = random.Random(seed)
    tasks, desc = {}, {}
    for i in range(n_per):
        while True:
            inrev = r.random() < 0.5
            word = [r.choice(WRAP_OUT) for _ in range(k - inrev)]
            if all(not (word[j] == "R" and word[j + 1] == "R") for j in range(len(word) - 1)):
                break
        Q, nmin, A, O, d, l = _rand_mealy(r)
        def make_gen(A=A, d=d, l=l, inrev=inrev, word=tuple(word)):
            def run(x):
                s, o = 0, []
                for a in x:
                    o.append(l[(s, a)]); s = d[(s, a)]
                return o
            def g(rr, lo, hi):
                x = [rr.choice(A) for _ in range(rr.randint(lo, hi))]
                y = run(x[::-1] if inrev else x)
                for w in word:
                    y = y[::-1] if w == "R" else y + x if w == "A" else x + y if w == "B" else y + x[::-1]
                return ["<bos>"] + x + ["="], y
            return g
        name = f"wrap{k}_{i}"
        tasks[name] = (make_gen(), (1, 8), (9, 10), [(30, 60), (100, 200)])
        desc[name] = f"{'I' if inrev else ''}{''.join(word)} hidden states {nmin} (of {Q}), inputs {len(A)}, outputs {len(O)}"
    return tasks, desc


def make_noise(seed_text, n_per=4):
    """metacognition controls (2026-12-04): tasks with no function behind the data. F: a hidden-state machine whose
    output symbols are each flipped with probability 0.1 on every draw; N: a decimal polynomial whose value is off by
    one on a fifth of the draws. The same input can come with two outputs, so no program of any language fits."""
    import chain2 as C
    seed = int(hashlib.sha256(("noise:" + seed_text).encode()).hexdigest(), 16)
    r = random.Random(seed)
    tasks, desc = {}, {}
    for i in range(n_per):
        Q, nmin, A, O, d, l = _rand_mealy(r)
        def make_gen(A=A, O=O, d=d, l=l):
            def g(rr, lo, hi):
                x = [rr.choice(A) for _ in range(rr.randint(lo, hi))]
                s, y = 0, []
                for a in x:
                    o = l[(s, a)]
                    if rr.random() < 0.1:
                        o = rr.choice([v for v in O if v != o])
                    y.append(o); s = d[(s, a)]
                return ["<bos>"] + x + ["="], y
            return g
        tasks[f"noi_F{i}"], desc[f"noi_F{i}"] = (make_gen(), (1, 8), (9, 10), [(30, 60), (100, 200)]), f"F noisy machine ({nmin} states)"
    for i in range(n_per):
        t = _poly(r, 1, 3, 3)
        fn = (lambda t_: (lambda v: _ev(t_, (v,))))(t)
        base_gen = C.t_fn(10, "", fn)
        def g(rr, lo, hi, bg=base_gen):
            p, y = bg(rr, lo, hi)
            if rr.random() < 0.2:
                v = int("".join(reversed(y))) + 1
                y = list(reversed(str(v)))
            return p, y
        tasks[f"noi_N{i}"], desc[f"noi_N{i}"] = (g, (1, 2), (2, 3), [(4, 5), (6, 8)]), f"N {_show(t)} off by one on 1/5"
    return tasks, desc


def make_del():
    """the 15 tasks of Deletang et al. (ICLR 2023) as ported in e_tasks.py (3-E0): an external benchmark never used
    in developing the CHAIN engines. Training lengths 1-10, judged at 11-20 / 21-30 / 31-40 (the benchmark's split)."""
    import e_tasks as E
    tasks, desc = {}, {}
    for t in E.SUITE:
        g = (lambda tt: (lambda rr, lo, hi: tuple(E.draw(tt, rr, lo, hi)[:2])))(t)
        tasks[f"del_{t}"] = (g, (1, 10), (1, 10), [(11, 20), (21, 30), (31, 40)])
        desc[f"del_{t}"] = f"{E.LEVEL[t]} {t}"
    return tasks, desc


def make_fin(seed_text, n_per=8):
    """a hidden family for reuse checks (2026-12-05): classification by a hidden state machine (the class is the
    machine's output after the last symbol). F1: one string; F2: two strings joined by '+', read as written; F3: one
    string, the class read after the string reversed. Machines and lengths are drawn from the seed only."""
    seed = int(hashlib.sha256(("fin:" + seed_text).encode()).hexdigest(), 16)
    r = random.Random(seed)
    tasks, desc = {}, {}
    for kind in ("F1", "F2", "F3"):
        for i in range(n_per):
            Q, nmin, A, O, d, l = _rand_mealy(r)
            A2 = A + (["+"] if kind == "F2" else [])
            if kind == "F2":                                  # the separator is read by the machine too
                for q in range(Q):
                    d[(q, "+")] = r.randrange(Q); l[(q, "+")] = r.choice(O)
            def make_gen(kind=kind, A=A, O=O, d=d, l=l):
                def g(rr, lo, hi):
                    if kind == "F2":
                        x1 = [rr.choice(A) for _ in range(rr.randint(1, max(1, hi // 2)))]
                        x2 = [rr.choice(A) for _ in range(rr.randint(1, max(1, hi // 2)))]
                        seq, prompt = x1 + ["+"] + x2, ["<bos>"] + x1 + ["+"] + x2 + ["="]
                    else:
                        x = [rr.choice(A) for _ in range(rr.randint(lo, hi))]
                        seq, prompt = (x[::-1] if kind == "F3" else x), ["<bos>"] + x + ["="]
                    s, o = 0, None
                    for a in seq:
                        o = l[(s, a)]; s = d[(s, a)]
                    return prompt, [o]
                return g
            name = f"fin_{kind}{i}"
            tasks[name] = (make_gen(), (1, 10), (1, 10), [(11, 20), (21, 30), (31, 40)])
            desc[name] = f"{kind} class = last output of a hidden machine ({nmin} states, {len(A)} inputs, {len(O)} outputs)"
    return tasks, desc


def make_rasp():
    """an external set never run before the REPAIR-STRUCT test (2026-12-05): the sequence tasks of Weiss et al. 2021
    (Thinking Like Transformers, RASP) and of Zhou et al. 2023 (What Algorithms can Transformers Learn?, RASP-L) that
    are not already in Deletang's suite, as defined in those papers, written here from their definitions. Training
    lengths 1-10, judged at 11-20 / 21-30 / 31-40. Choices of ours: alphabet 0-4 (Dyck: 0='(', 1=')', 2='[', 3=']'),
    sort with repeated tokens (Weiss sorts distinct keys; a 5-token alphabet cannot give long distinct inputs),
    counts written as numerals, Dyck outputs T/P/F per prefix, most-frequent ties by first occurrence, mode ties by
    smallest token."""
    from collections import Counter

    def gen(f, alpha=("0", "1", "2", "3", "4")):
        def g(rr, lo, hi):
            x = [rr.choice(alpha) for _ in range(rr.randint(lo, hi))]
            return ["<bos>"] + x + ["="], f(x)
        return g

    def dyck(x, pairs):
        st, out, broken = [], [], False
        for t in x:
            if not broken:
                if t in pairs:
                    st.append(t)
                elif st and pairs[st[-1]] == t:
                    st.pop()
                else:
                    broken = True
            out.append("F" if broken else ("T" if not st else "P"))
        return out

    def hist(x):
        c = Counter(x); return [str(c[t]) for t in x]

    def double_hist(x):
        c = Counter(x); return [str(sum(1 for u in c if c[u] == c[t])) for t in x]

    def most_freq(x):
        c = Counter(x); first = {}
        for i, t in enumerate(x):
            first.setdefault(t, i)
        return sorted(c, key=lambda t: (-c[t], first[t]))

    def mode(x):
        c = Counter(x); return [min(c, key=lambda t: (-c[t], t))]
    T = {"w_reverse": gen(lambda x: x[::-1]), "w_hist": gen(hist), "w_double_hist": gen(double_hist),
         "w_sort": gen(sorted), "w_most_freq": gen(most_freq),
         "w_dyck1": gen(lambda x: dyck(x, {"0": "1"}), ("0", "1")),
         "w_dyck2": gen(lambda x: dyck(x, {"0": "1", "2": "3"}), ("0", "1", "2", "3")),
         "z_mode": gen(mode), "z_copy": gen(lambda x: list(x))}
    tasks = {f"rasp_{k}": (g, (1, 10), (1, 10), [(11, 20), (21, 30), (31, 40)]) for k, g in T.items()}
    return tasks, {k: k[5:] for k in tasks}
