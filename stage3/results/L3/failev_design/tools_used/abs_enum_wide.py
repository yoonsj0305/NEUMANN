"""abs_enum with wider concept numbers (binary concepts from 120, leaves from 200, up to 57 concepts per arity). The frozen abs_enum.py and
labs_enum.c are not touched. Same logical work and answers; checked by abs_code_collision_test.py."""
"""nsub with an extended operation list (ABS study). nsub.solve is used as it is; only its enumerator call is answered here, by the
C program labs_enum_wide.c (measurement tool: same logical work) or, for checking, by the plain Python version below.
  python3 abs_enum.py check        empty language: equal to nsub's own enumerator and to the recorded RESET runs;
                                   random languages: C program equal to the Python version (term, work, under many deadlines)"""
import ctypes, hashlib, json, os, random, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
from nsub import run as R, search as Q, solve as S, supply
from nsub.apply import Fn
from nsub.ctx import Config, Context
from nsub.sem import _U, _B, BOUND
from abs_lang import LEAVES, Lang, ops
K = json.load(open(os.path.join(HERE, "results/L3/phaseB/ar58/calibration.json")))["k_cpu_per_application"]
CODE = {o: i for i, o in enumerate(list(_U) + list(_B))}; OPS = list(CODE); MAXI = 48
_SRC = open(os.path.join(HERE, "labs_enum_wide.c"), "rb").read(); SO = f"/tmp/labs_enum_wide_{hashlib.sha256(_SRC).hexdigest()[:12]}.so"
if not os.path.exists(SO):
    subprocess.run(["gcc", "-O3", "-march=native", "-fno-math-errno", "-ffp-contract=off", "-shared", "-fPIC", "-o", SO + f".{os.getpid()}", os.path.join(HERE, "labs_enum_wide.c"), "-lm"], check=True)
    os.replace(SO + f".{os.getpid()}", SO)
_L = ctypes.CDLL(SO); D, I64, I32, P = ctypes.c_double, ctypes.c_int64, ctypes.c_int32, ctypes.POINTER
_L.enum_lang.argtypes = [ctypes.c_int] * 3 + [P(D), P(D), ctypes.c_int, P(I32), ctypes.c_int, P(I32), ctypes.c_int, I64, D, D, P(I64), P(I32), ctypes.c_int, P(I64), P(I64), P(ctypes.c_int), P(I64), P(ctypes.c_int)]
_AP, _ST, _CK, _CUT, _SZ, _NL, _OUT = I64(0), I64(0), I64(0), ctypes.c_int(0), (I64 * 64)(), ctypes.c_int(0), (I32 * 4096)()
MEMO, STATS = {}, {"calls": 0, "answered_again": 0, "stored_max": 0}
EMPTY = Lang()


def compiled(lang):
    if not hasattr(lang, "_prog"):
        def post(t):
            if isinstance(t, str):
                return [20 + int(t[1])] if t[0] == "#" else [30 + LEAVES.index(t)]
            return [x for c in t[1:] for x in post(c)] + [CODE[t[0]]]
        def rows(a):
            r = []
            for c in lang.c:
                if c["arity"] == a:
                    p = post(c["body"]); assert len(p) <= MAXI; r += [len(p), ops(c["body"])] + p + [0] * (MAXI - len(p))
            return (I32 * max(1, len(r)))(*r)
        by = {a: [c for c in lang.c if c["arity"] == a] for a in (0, 1, 2)}
        lang._prog = (by, rows(1), rows(2), 5 + sum(ops(c["body"]) for c in by[1]), 7 + sum(ops(c["body"]) for c in by[2]))
    return lang._prog


def ev(t, env):
    """a term on one observation in nsub's semantics (None if undefined or out of bounds)"""
    if isinstance(t, str):
        return env[t]
    a = [ev(c, env) for c in t[1:]]
    if None in a:
        return None
    v = _U[t[0]](*a) if len(a) == 1 else _B[t[0]](*a)
    return None if v is None or v > BOUND else v


def with_leaves(lang, leaves, ctx):
    """own leaves, then the concepts without holes that are defined here; their applications are charged"""
    out, m = dict(leaves), len(leaves["x"])
    for c in compiled(lang)[0][0]:
        ctx.apps[0] += ops(c["body"]) * m
        v = tuple(ev(c["body"], {k: leaves[k][i] for k in LEAVES}) for i in range(m))
        if None not in v:
            out[c["name"]] = v
    return out


def _first_failed(a0, k, t_end, sizes, cu, cb):
    def seg(start, step, cnt):
        bad = lambda i: (a0 + start + i * step) * k > t_end
        if cnt == 0 or not bad(cnt - 1): return None
        lo, hi = 0, cnt - 1
        while lo < hi:
            mid = (lo + hi) // 2
            if bad(mid): hi = mid
            else: lo = mid + 1
        return start + lo * step
    off, s = 0, 0
    while True:
        s += 1
        if s > len(sizes): return None
        r = seg(off, cu, sizes[s - 1])
        if r is not None: return r
        off += cu * sizes[s - 1]
        for a in range(s):
            step = cb * sizes[s - 1 - a]; r = seg(off, step, sizes[a])
            if r is not None: return r
            off += step * sizes[a]


def _again(rec, a0, k, t_end):
    r, used, chk, cut, sizes, cu, cb = rec
    if cut:
        if not (a0 + used) * k > t_end: return None
    elif chk is None or not (a0 + chk) * k > t_end:
        return r, used
    f = _first_failed(a0, k, t_end, sizes, cu, cb)
    return None if f is None else (None, f)


def enum_first(leaves, ys, ctx, t_end, max_ops=None, need=(), tag="main", depth=0):
    """nsub.search.enum_first for the language ctx.lang; no knowledge leaf"""
    assert not need and list(leaves) == list(LEAVES)
    c0, start = time.process_time(), ctx.apps[0]; m = len(ys); lang = ctx.lang
    by, pu, pb, ku, kb = compiled(lang); L = with_leaves(lang, leaves, ctx); a0 = ctx.apps[0]
    names, flat = list(L), [x for v in L.values() for x in v]
    lv, yv = (D * len(flat))(*flat), (D * m)(*ys)
    key = hashlib.blake2b(bytes(lv) + bytes(yv) + repr((names, max_ops, lang.key)).encode(), digest_size=16).digest()
    got = _again(MEMO[key], a0, ctx.k, t_end) if key in MEMO else None
    if got is not None:
        STATS["answered_again"] += 1; r = got[0]; ctx.apps[0] = a0 + got[1]
    else:
        n = _L.enum_lang(len(names), 4, m, lv, yv, len(by[1]), pu, len(by[2]), pb, -1 if max_ops is None else max_ops, a0, ctx.k, t_end, ctypes.byref(_AP), _OUT, 4096,
                         ctypes.byref(_ST), ctypes.byref(_CK), ctypes.byref(_CUT), _SZ, ctypes.byref(_NL))
        assert n != -2, "too many concepts"
        if n < 0 or n > 4096:
            raise MemoryError("enumerator capacity")
        pos = [0]

        def rd():
            o = _OUT[pos[0]]; pos[0] += 1
            if o >= 200: return names[o - 200]
            if o >= 120: return (by[2][o - 120]["name"], rd(), rd())
            if o >= 40: return (by[1][o - 40]["name"], rd())
            return (OPS[o], rd()) if o < 5 else (OPS[o], rd(), rd())
        r = rd() if n else None; ctx.apps[0] = _AP.value
        MEMO[key] = (r, _AP.value - a0, None if _CK.value < 0 else _CK.value - a0, bool(_CUT.value), tuple(_SZ[:_NL.value]), ku * m, kb * m)
        STATS["stored_max"] = max(STATS["stored_max"], _ST.value)
    STATS["calls"] += 1
    Q._record(ctx, tag, depth, leaves, ys, max_ops, need, r, start, c0)
    return r


def plain(leaves, ys, ctx, t_end, max_ops=None, need=(), tag="main", depth=0):
    """the same enumeration written as nsub.search._fresh is, with the longer lists (reference for the C program; also the engine
    of the real-CPU runs)"""
    lang = ctx.lang; k, ap, m = ctx.k, ctx.apps, len(ys); L = with_leaves(lang, leaves, ctx)
    env = [{q: leaves[q][i] for q in LEAVES} for i in range(m)]; rng = range(m)

    def base1(f): return lambda v: tuple(f(a) for a in v)
    def base2(f): return lambda v, w: tuple(f(a, b) for a, b in zip(v, w))
    def con1(b): return lambda v: tuple(ev(b, {**env[i], "#0": v[i]}) for i in rng)
    def con2(b): return lambda v, w: tuple(ev(b, {**env[i], "#0": v[i], "#1": w[i]}) for i in rng)
    U = [(o, base1(f), 1) for o, f in _U.items()] + [(c["name"], con1(c["body"]), ops(c["body"])) for c in lang.c if c["arity"] == 1]
    B = [(o, base2(f), 1) for o, f in _B.items()] + [(c["name"], con2(c["body"]), ops(c["body"])) for c in lang.c if c["arity"] == 2]
    wu = ctx.mode == "wu"; now = (lambda: ap[0] * k) if wu else ctx.now
    seen, lv = {}, {0: []}
    for name, v in L.items():
        if v not in seen:
            seen[v] = name; lv[0].append(v)
    if ys in seen:
        return seen[ys]
    s = 0
    while max_ops is None or s < max_ops:
        s += 1; cur = {}
        for v in lv[s - 1]:
            if now() > t_end: return None
            t = seen[v]
            for name, f, c in U:
                w = f(v); ap[0] += c * m
                if any(b is None or b > BOUND for b in w) or w in seen or w in cur: continue
                cur[w] = (name, t)
                if w == ys: return cur[w]
        for a in range(s):
            for v1 in lv[a]:
                if now() > t_end: return None
                t1 = seen[v1]
                for v2 in lv[s - 1 - a]:
                    t2 = seen[v2]
                    for name, f, c in B:
                        w = f(v1, v2); ap[0] += c * m
                        if any(b is None or b > BOUND for b in w) or w in seen or w in cur: continue
                        cur[w] = (name, t1, t2)
                        if w == ys: return cur[w]
        if not cur: return None
        seen.update(cur); lv[s] = list(cur)
    return None


# ---------------------------------------------------------------- one problem with a language
def context(f, mode="wu"):
    return Context(Config(**dict(R.CONFIGS["C2c"], cpu=20.0 * f)), mode, K)


def widen(st, lang):
    """the structure in base operations"""
    return ("T", lang.expand(st[1]), None) if st[0] == "T" else ("R", st[1], None, (st[3][0], widen(st[3][1], lang)))


def attempt(o, lang, f, arm="ML", mode="wu", enum=None):
    """nsub.solve on one problem, no stored functions, the given language. Returns the record and the solution for the learner"""
    S.enum_first = enum or enum_first
    ctx = context(f, mode); ctx.lang = lang; tab = {o["offset"] + j: v for j, v in enumerate(o["fit"])}; st = pred = unk = sol = None; c0 = time.process_time()
    try:
        st = S.solve(tab, {}, [], 0, arm, ctx.now() + ctx.cfg.cpu, [], ctx, None, [])
        a = ctx.apps[0]
        if st is not None:
            wide = widen(st, lang); fn = R.build_fn(tab, wide, {}, ctx); pred = [fn(n) for n in o["judged_idx"]]
            q, t = wide, tab
            while q[0] == "R":
                t, q = q[3]
            sol = (q[1], supply.observed(t)[2])
    except MemoryError:
        st = pred = sol = None; unk = "memory"; a = ctx.apps[0]
    ctx.end_task()
    r = {"id": o["id"], "s": S.show(st) if st else None, "z": S.ssize(st) if st else None, "p": pred, "a": a}
    if unk: r["unk"] = unk
    if mode != "wu": r["cpu"] = time.process_time() - c0
    return r, sol


def check():
    import contextlib, io, tarfile
    import l3pc_fast
    from abs_lang import Solution, form, shadow, stitch
    r = random.Random(5); res = {}
    fit = json.load(open(os.path.join(HERE, "results/L3/phaseC/sep/dev_fit.json")))
    ref = {}
    for s in ("REL", "UNREL", "REL59", "HID59", "UNREL59"):
        for x in json.load(open(os.path.join(HERE, f"results/L3/sep/pilot/{s}.json")))["runs"]:
            if x["arm"] == "RESET-4": ref[s, x["factor"]] = x["tasks"]
    n = same = 0; sols = []
    for (s, f), T in ref.items():
        MEMO.clear() if f == 4 else None
        for o, t in zip(fit[s], T):
            a, sol = attempt(o, Lang(), f); n += 1; same += (a["s"], a["p"], a["a"]) == (t["s"], t["p"], t["a"])
            if f == 1 and sol: sols.append(Solution(*sol))
    res["empty language = recorded runs without knowledge"] = [same, n]
    ok = m = 0; MEMO.clear()                                                # C against Python, random languages and deadlines
    langs = [Lang(), form(sols[:60]), stitch(sols[:60], 8)]; langs += [shadow(l, f"chk{i}") for l in langs[1:] for i in (1, 2)]
    pool = [(s, o) for s in fit for o in fit[s]]
    for l in langs:
        for s, o in r.sample(pool, 14):
            tab = {o["offset"] + j: v for j, v in enumerate(o["fit"])}; xs, ys, base = supply.observed(tab)
            for f in (0.002, 0.01, 0.03):
                cx = [context(f), context(f)]
                for c in cx: c.lang = l; c.apps[0] = 7777
                e = r.random() * 0.4 + 0.6; q = [fn(base, ys, c, 20 * f * e, r2) for fn, c, r2 in ((enum_first, cx[0], None), (plain, cx[1], None))]
                m += 1; ok += q[0] == q[1] and cx[0].apps[0] == cx[1].apps[0]
            for mo in (1, 2):
                cx = [context(1), context(1)]
                for c in cx: c.lang = l
                q = [fn(base, ys, c, 1e9, mo) for fn, c in ((enum_first, cx[0]), (plain, cx[1]))]; m += 1; ok += q[0] == q[1] and cx[0].apps[0] == cx[1].apps[0]
    res["C program = Python version"] = [ok, m]; res["languages"] = [l.counts() for l in langs]
    # repeated calls under other deadlines: from the record and afresh
    ok = m = 0
    for l in langs[1:3]:
        for s, o in r.sample(pool, 25):
            tab = {o["offset"] + j: v for j, v in enumerate(o["fit"])}; xs, ys, base = supply.observed(tab); MEMO.clear()
            a = []
            for f in (0.4, 0.2, 0.07, 0.01): c = context(f); c.lang = l; q = enum_first(base, ys, c, 20 * f); a.append((q, c.apps[0]))
            for f, w in zip((0.4, 0.2, 0.07, 0.01), a): MEMO.clear(); c = context(f); c.lang = l; q = enum_first(base, ys, c, 20 * f); m += 1; ok += (q, c.apps[0]) == w
    res["answers from the record = fresh"] = [ok, m]
    print(json.dumps(res)); assert all(v[0] == v[1] for k, v in res.items() if k != "languages")


if __name__ == "__main__" and sys.argv[1:] == ["check"]:
    check()
