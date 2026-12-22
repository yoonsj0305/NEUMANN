"""Evaluator side of the ABS study (results/L3/ABS_CONTRACT.md): problem groups and their hidden terms. Never imported by the engine
side. The seed is the hash of the frozen commit, so the groups do not exist before the freeze.
  python3 abs_world.py dev                 development groups (seed "ABS-DEV")            -> results/L3/abs/dev_{fit,truth}.json
  python3 abs_world.py long                one long external learning stream (record)      -> results/L3/abs/long_fit.json
  python3 abs_world.py seal <commit hash>  the sealed groups                              -> results/L3/abs/{fit,truth}.json
Groups, each 80 learning problems (in order) and 200 evaluation problems (150 in E):
  W1-W10 a hidden library of M random concepts is shared by the group. Its concepts are never shown to the engine: the problems are
         sequences whose terms use one or two of them, with other operations around them
  U1-U10 the same generator, but every problem draws its own concepts: same shapes and sizes, nothing shared (control)
  E1-E5  OEIS (oeis/oeisdata f18a7c94, blocks A200-A389 not used before): sequences linked to another one by the relation rule of the
         separation test; learning and evaluation problems come from different linked families (E for external)
Every generated problem of a group has a law of its own: no two of the 140 terms are the same function of (x, r1, r2, r3).
A problem is an integer sequence: 16 terms to fit, the next 14 to predict."""
import collections, hashlib, json, math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "results/L3/abs")
from abs_lang import BN, LEAVES, PROBE, UN, leaves, ops, subst, value
from abs_enum import ev
import numpy as np
M, NT, NE, GROUPS = 8, 80, 200, 10
USES, AROUND = (4, 4, 2), (2, 5, 3)                     # weights of 1, 2, 3 uses of concepts and of 0, 1, 2 other operations
BITS = 40                                              # least information in the 13 fitted values (sum of log2(1 + value))
STRATA = {3: 20, 4: 30, 5: 50}                          # percent of problems whose shortest fitting base term has 3, 4, >= 5 operations
BOUND = 10 ** 15


def tree(r, u, b, leaf):
    """a random term with u unary and b binary operations"""
    if u + b == 0:
        return leaf()
    if r.random() < u / (u + b):
        return (r.choice(UN), tree(r, u - 1, b, leaf))
    b1 = r.randint(0, b - 1); u1 = r.randint(0, u); a = tree(r, u1, b1, leaf)
    return (r.choice(BN), a, tree(r, u - u1, b - 1 - b1, leaf))


def small_functions():
    """values on the probe inputs of every term with at most two operations over three holes and the leaves"""
    A = ("#0", "#1", "#2") + LEAVES; e = dict(PROBE.e); r = random.Random("ABS-H2"); e["#2"] = np.array([float(r.randint(0, 60)) for _ in range(len(e["x"]))])
    lv = [{}, {}, {}]; seen = {}
    k = PROBE._k
    for l in A: lv[0][k(e[l])] = l
    seen.update(lv[0])
    from abs_lang import _bi, _un
    vec = {q: np.frombuffer(q) for q in lv[0]}
    for s in (1, 2):
        cur = {}
        def add(v):
            q = k(v)
            if q not in seen and q not in cur: cur[q] = 1
        lo = lambda i: [np.where(np.frombuffer(q) < 0, np.nan, np.frombuffer(q)) for q in lv[i]]
        for a in lo(s - 1):
            for o in UN: add(_un(o, a))
        for i in range(s):
            L, Rr = lo(i), lo(s - 1 - i)
            for a in L:
                for b in Rr:
                    for o in BN: add(_bi(o, a, b))
        lv[s] = cur; seen.update(cur)
    return e, [set(x) for x in lv]


_E, _SMALL = None, None


def concept(r):
    """a random concept: 2 or 3 operations, 1 to 3 holes (each used), an own quantity in one of five places; not expressible with
    fewer operations, defined on most inputs, depending on every hole"""
    global _E, _SMALL
    if _E is None:
        _E, _SMALL = small_functions()
    while True:
        k, h = r.choice((2, 3)), r.choices((1, 2, 3), (3, 5, 2))[0]; nb = sum(r.random() < 7 / 12 for _ in range(k)); L = nb + 1
        if L < h: continue
        t = tree(r, k - nb, nb, lambda: r.choice(LEAVES) if r.random() < 0.2 else f"#{r.randrange(h)}")
        H = [l for l in leaves(t) if l[0] == "#"]
        if set(H) != {f"#{i}" for i in range(h)}: continue
        v = value(t, _E); q = PROBE._k(v)
        if np.isnan(v).mean() > 0.2 or len(set(v)) < 10 or any(q in _SMALL[i] for i in range(k)): continue
        if any(PROBE._k(value(t, {**_E, f"#{i}": _E[f"#{i}"][::-1]})) == q for i in range(h)): continue
        return {"arity": h, "body": t}


def decidable(t, v, off):
    """the shown part can decide the law: the 13 fitted values carry at least BITS bits, and whatever parts of the term coincide on
    them (with each other, with a quantity or with a constant up to 3) coincide on the 14 judged ones too"""
    if sum(math.log2(1 + v[n]) for n in range(3, 16)) < BITS: return False
    rows = [{"x": off + n, "r1": v[n - 1], "r2": v[n - 2], "r3": v[n - 3]} for n in range(3, 30)]; P = set(LEAVES)

    def walk(u):
        P.add(u)
        if not isinstance(u, str):
            for c in u[1:]: walk(c)
    walk(t); seen = {(c,) * 13: (c,) * 14 for c in range(4)}
    for u in sorted(P, key=repr):
        w = [ev(u, e) for e in rows]
        if seen.setdefault(tuple(w[:13]), tuple(w[13:])) != tuple(w[13:]): return False
    return True


def problem(r, H):
    """a random term of 1-3 uses of the concepts H and 0-2 base operations; expanded to base operations; its sequence"""
    while True:
        nh, nb = r.choices((1, 2, 3), USES)[0], r.choices((0, 1, 2), AROUND)[0]; use = [r.randrange(len(H)) for _ in range(nh)]
        kinds = [("h", i) for i in use] + [("b", None)] * nb; r.shuffle(kinds)

        def build(ks):
            if not ks: return r.choice(LEAVES)
            (q, i), rest = ks[0], ks[1:]
            n = H[i]["arity"] if q == "h" else (1 if r.random() < 5 / 12 else 2)
            parts = [[] for _ in range(n)]
            for z in rest: parts[r.randrange(n)].append(z)
            a = [build(p) for p in parts]
            if q == "h": return subst(H[i]["body"], {f"#{j}": x for j, x in enumerate(a)})
            return (r.choice(UN), a[0]) if n == 1 else (r.choice(BN), a[0], a[1])
        t = build(kinds); L = set(leaves(t)); off = r.choice((0, 1)); summed = r.random() < 0.25
        v = [r.randint(0, 5) for _ in range(3)]; ok = True
        for n in range(3, 31):
            w = ev(t, {"x": off + n, "r1": v[n - 1], "r2": v[n - 2], "r3": v[n - 3]})
            if w is None: ok = False; break
            v.append(w)
        if not ok or not decidable(t, v, off): continue
        if summed:
            s = [r.randint(0, 5)]
            for w in v[1:]: s.append(s[-1] + w)
            v = s
        v = v[:30]
        if max(v) > BOUND or len(set(v[:16])) < 5 or len(set(v[16:])) < 3: continue
        return {"term": t, "k": ops(t), "uses": sorted(use), "summed": summed, "offset": off, "v": v}


def shortest(p):
    """operations of the shortest base term that fits the 16 shown terms (of the inner sequence if summed), by exhaustive
    enumeration up to four operations; 5 means at least five"""
    import abs_enum as A
    from nsub import supply
    v = p["v"][:16]; tab = {p["offset"] + j: x for j, x in enumerate(v)}
    if p["summed"]: tab = {n: tab[n] - tab[n - 1] for n in tab if n - 1 in tab}
    xs, ys, base = supply.observed(tab); c = A.context(1); c.lang = A.EMPTY; A.MEMO.clear()
    t = A.enum_first(base, ys, c, 1e18, 4); A.MEMO.clear()
    return ops(t) if t is not None else 5


def world(seed, shared):
    """learning and evaluation problems of one group, all with different first 16 terms and different laws"""
    r = random.Random(seed); H = [concept(r) for _ in range(M)] if shared else None
    part = {z: [n * w // 100 for n in (NT, NE)] for z, w in STRATA.items()}; out, seen, tried = {z: [] for z in STRATA}, set(), 0
    while any(len(out[z]) < sum(part[z]) for z in STRATA):
        lib = H if shared else [concept(r) for _ in range(M)]; tried += 1
        p = problem(r, lib); q = {tuple(p["v"][:16]), PROBE.raw(p["term"])}
        if q & seen: continue
        z = p["shortest"] = shortest(p)
        if z not in out or len(out[z]) >= sum(part[z]): continue
        seen |= q; out[z].append(p)
    L = [p for z in STRATA for p in out[z][:part[z][0]]]; V = [p for z in STRATA for p in out[z][part[z][0]:]]
    r.shuffle(L); r.shuffle(V)
    return H, L + V, tried


# ---------------------------------------------------------------- external sequences
RANGES = ((200, 237), (238, 275), (276, 313), (314, 351), (352, 389))


def external(seed, ranges, ne, more, nt=NT):
    """more: files whose sequences (and structural copies of them) are left out too"""
    import l3pc_sepdata as Q
    skip = Q.used() | {o["id"] for v in json.load(open(os.path.join(HERE, "results/L3/sep/sep_fit.json"))).values() for o in v}
    skip |= {o["id"] for f in more for v in json.load(open(os.path.join(HERE, "results/L3/abs", f))).values() for k in v for o in v[k] if o["id"][0] == "A"}
    lo, hi = ranges[0][0], ranges[-1][1]; D, n = Q.drop_copies(Q.load([f"A{i:03d}" for i in range(lo, hi + 1) if os.path.isdir(os.path.join(Q.SRC, f"A{i:03d}"))], skip), skip); P = Q.shared(D)
    out = {}
    for g, (a0, b0) in enumerate(ranges, 1):
        r = random.Random(f"{seed}|E{g}"); ok = {a for a in D if a0 <= int(a[1:4]) <= b0}
        comps = families([p for p in P if p[0] in ok and p[2] in ok]); r.shuffle(comps); parts = [[], []]
        for c in comps:                                    # whole families, at most eight of one, to the side that needs them
            r.shuffle(c); i = 0 if len(parts[0]) < nt else 1
            if len(parts[1]) >= ne and i: break
            parts[i] += c[:8]
        L, V = parts[0][:nt], parts[1][:ne]; r.shuffle(L); r.shuffle(V)
        assert len(L) == nt and len(V) == ne, (g, len(L), len(V))
        out[f"E{g}"] = [{"id": a, "offset": D[a]["off"], "v": D[a]["vals"][:30]} for a in L + V]
    return out, {"eligible": len(D), "linked pairs": len(P), "copies removed": n}


def families(P):
    adj = collections.defaultdict(set)
    for a, i, b, j in P: adj[a].add(b); adj[b].add(a)
    out, seen = [], set()
    for x in sorted(adj):
        if x in seen: continue
        c, st = set(), [x]
        while st:
            y = st.pop()
            if y not in c: c.add(y); st += adj[y]
        seen |= c; out.append(sorted(c))
    return out


def long_stream(n=640):
    """learning problems from A000-A199 (linked families without any evaluation problem of the development groups), random order"""
    import l3pc_sepdata as Q
    skip = Q.used() | {o["id"] for v in json.load(open(os.path.join(HERE, "results/L3/sep/sep_fit.json"))).values() for o in v}
    D, _ = Q.drop_copies(Q.load([f"A{i:03d}" for i in range(200)], skip), skip); dev = json.load(open(os.path.join(OUT, "dev_fit.json"))); r = random.Random("ABS-LONG")
    no = {o["id"] for s in dev if s[0] == "E" for o in dev[s]["eval"]}; F = [c for c in families(Q.shared(D)) if not no & set(c)]; r.shuffle(F); L = []
    for c in F: r.shuffle(c); L += c[:8]
    print("linked", sum(map(len, F)), "families", len(F), "usable", len(L)); L = L[:n]; r.shuffle(L); assert len(L) == n
    json.dump({"LONG": {"learn": [{"id": a, "offset": D[a]["off"], "fit": D[a]["vals"][:16], "judged_idx": [D[a]["off"] + j for j in range(16, 30)]} for a in L], "eval": []}}, open(os.path.join(OUT, "long_fit.json"), "w"))
    print("long_fit.json", hashlib.sha256(open(os.path.join(OUT, "long_fit.json"), "rb").read()).hexdigest())


def write(seed, prefix, ranges, ne, more=()):
    fit, truth = {}, {}
    for kind, shared in (("W", True), ("U", False)):
        for g in range(1, GROUPS + 1):
            H, P, tried = world(f"{seed}|{kind}{g}", shared); s = f"{kind}{g}"; print(s, "drawn", tried, flush=True)
            pack = lambda i, p: {"id": f"{s}-{i:03d}", "offset": p["offset"], "fit": p["v"][:16], "judged_idx": [p["offset"] + j for j in range(16, 30)]}
            fit[s] = {"learn": [pack(i, p) for i, p in enumerate(P[:NT])], "eval": [pack(i, p) for i, p in enumerate(P[NT:], NT)]}
            truth[s] = {"library": H, "problems": {f"{s}-{i:03d}": {"judged": p["v"][16:30], "term": p["term"], "k": p["k"], "shortest": p["shortest"], "uses": p["uses"] if shared else [], "summed": p["summed"]} for i, p in enumerate(P)}}
    E, info = external(seed, ranges, ne, more)
    for s, P in E.items():
        pack = lambda p: {"id": p["id"], "offset": p["offset"], "fit": p["v"][:16], "judged_idx": [p["offset"] + j for j in range(16, 30)]}
        fit[s] = {"learn": [pack(p) for p in P[:NT]], "eval": [pack(p) for p in P[NT:]]}
        truth[s] = {"library": None, "problems": {p["id"]: {"judged": p["v"][16:30]} for p in P}}
    os.makedirs(OUT, exist_ok=True)
    for name, x in ((f"{prefix}fit.json", fit), (f"{prefix}truth.json", truth)):
        dst = os.path.join(OUT, name); assert not os.path.exists(dst) or prefix, dst
        json.dump(x, open(dst, "w")); print(name, hashlib.sha256(open(dst, "rb").read()).hexdigest())
    print("groups", {s: (len(v["learn"]), len(v["eval"])) for s, v in fit.items()}); print("external", info)


if __name__ == "__main__":
    if sys.argv[1] == "dev":
        write("ABS-DEV", "dev_", ((0, 40), (41, 80), (81, 120), (121, 160), (161, 199)), 60)
    elif sys.argv[1] == "long":
        long_stream()
    elif sys.argv[1] == "seal":
        assert len(sys.argv[2]) == 40; write(sys.argv[2], "", RANGES, 150, ("dev_fit.json", "long_fit.json"))
