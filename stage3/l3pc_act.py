"""Activation analysis on the 464 used tasks (no engine change, no new data). Question: can "which knowledge does this problem
need" be derived from what the substrate already computes?
  python3 l3pc_act.py need <stream> [cfg]  C-5S (or C5, C2c) with the two searches that take knowledge as an extra leaf replaced, in this process
                                        only, by demand matching (l3pc_match.c): the problem's own terms are enumerated once and
                                        every offered item is tested against what the target still demands. A probe of a
                                        derivation on used data, not an engine
  python3 l3pc_act.py evidence <stream> the same runs, with what each answer had to beat: the number of hypotheses compared with
                                        the target before it, and the length of the target without it
  python3 l3pc_act.py check <stream>    the matching tool against the engine's own short search, item by item (same smallest size
                                        with at most two operations), and against a plain Python version of the inverse part
  python3 l3pc_act.py limits <stream>   the probe with the knowledge terms limited to 2, 3 or 4 operations, and with every search
                                        limited to as many hypotheses as the observations can tell apart: 2^(shortest description
                                        of the target without an answer - margin)
  python3 l3pc_act.py ledger <stream>   C-4 and C-5S streams at five budgets with every search call attributed: path, the
                                        knowledge item that opened it, repeated calls, items whose values are already in the
                                        problem's own small terms, and the part of each knowledge search that uses no knowledge
Logical work is counted by the verified measurement tool (l3pc_fast). Output: results/L3/phaseC/act/"""
import collections, contextlib, hashlib, io, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "results/L3/phaseC/act")
import l3pc_fast as F
from nsub import run as R, solve as S
from nsub.ctx import Config, Context
K = json.load(open(os.path.join(HERE, "results/L3/phaseB/ar58/calibration.json")))["k_cpu_per_application"]
FIT = json.load(open(os.path.join(HERE, "results/L3/phaseC/sep/dev_fit.json")))
BUDGETS = (4, 1, 0.5, 0.15, 0.05)
CALLS = []


def recorder(leaves, ys, ctx, t_end, max_ops=None, need=(), tag="main", depth=0):
    a0 = ctx.apps[0]
    r = F.enum_first(leaves, ys, ctx, t_end, max_ops, need, tag, depth)
    vs = list(leaves.values()); m = len(ys)
    flat = [x for v in vs for x in v]
    key = hashlib.blake2b(bytes((F._D * len(flat))(*flat)) + bytes((F._D * m)(*ys)) + repr((list(leaves), max_ops, list(need))).encode(), digest_size=16).digest()
    rec = F.MEMO.get(key)
    CALLS.append({"tag": tag, "depth": depth, "owner": ctx.owner, "apps": ctx.apps[0] - a0, "found": r is not None, "key": key.hex()[:16],
                  "table": hashlib.md5(repr((leaves["x"], leaves["r1"], leaves["r2"], leaves["r3"], ys)).encode()).hexdigest()[:12],
                  "z": leaves.get("z"), "cap": max_ops, "sizes": rec[4] if rec else None, "m": m})
    return r


def level_work(sizes, s, m):
    """applications of level s (1-based) given the sizes of the finished levels below it"""
    return 5 * m * sizes[s - 1] + 7 * m * sum(sizes[a] * sizes[s - 1 - a] for a in range(s))


BASE = {}


def base_bank(xs_key, leaves, m):
    """level sizes and vectors of the problem's own terms with at most two operations (without knowledge)"""
    if xs_key not in BASE:
        from nsub.sem import _U, _B, BOUND
        seen, lv = {}, [[]]
        for n, v in leaves.items():
            if n != "z" and v not in seen:
                seen[v] = 0; lv[0].append(v)
        for s in (1, 2):
            cur = []
            def add(w):
                if None in w or max(w) > BOUND or w in seen:
                    return
                seen[w] = s; cur.append(w)
            for v in lv[s - 1]:
                for op in _U.values():
                    add(tuple(op(a) for a in v))
            for a in range(s):
                for v1 in lv[a]:
                    for v2 in lv[s - 1 - a]:
                        for op in _B.values():
                            add(tuple(op(p, q) for p, q in zip(v1, v2)))
            lv.append(cur)
        BASE[xs_key] = ([len(l) for l in lv], seen)
    return BASE[xs_key]


def z_calls(leaves, ys):
    """for a search with a knowledge leaf: the smallest number of operations with which the problem's own terms already give
    these values (None if more than two), and the problem's own level sizes"""
    m = len(ys)
    k = hashlib.md5(repr([leaves[n] for n in ("x", "r1", "r2", "r3")]).encode()).hexdigest()
    sizes, seen = base_bank(k, leaves, m)
    return seen.get(leaves["z"]), sizes


def run_arm(tasks, cfg, f, arm="ML", removed=None):
    """one stream with every search call recorded; removed(o, active) may shrink the offered items (analysis only)"""
    F.install(); S.enum_first = recorder_z
    ctx = Context(Config(**dict(R.CONFIGS[cfg], cpu=20.0 * f)), "wu", K)
    per, aud = [], {}

    def probe(i, o, tab, lib, meta, active):
        if i:
            per.append(list(CALLS))
        CALLS.clear()
    with contextlib.redirect_stdout(io.StringIO()):
        out = R.run_stream(tasks, arm, ctx, aud, probe)
    per.append(list(CALLS)); CALLS.clear()
    F.MEMO.clear(); BASE.clear()
    return out, per


def recorder_z(leaves, ys, ctx, t_end, max_ops=None, need=(), tag="main", depth=0):
    r = recorder(leaves, ys, ctx, t_end, max_ops, need, tag, depth)
    if "z" in leaves:
        c = CALLS[-1]; c["syn"], c["base"] = z_calls(leaves, ys)
    return r


def ledger(stream):
    tasks, res = FIT[stream], {}
    for cfg, name in (("C2c", "C-4"), ("C5S", "C-5S")):
        for f in BUDGETS:
            t0 = time.time(); out, per = run_arm(tasks, cfg, f)
            rows = []
            for t, calls in zip(out, per):
                c = collections.Counter(); seen = {}
                for q in calls:
                    know = q["owner"] is not None; a = q["apps"]
                    c[("knowledge " if know else "own ") + q["tag"]] += a
                    if q["key"] in seen:                                # the same leaves, target and limit again in this task
                        c["repeat" + (" knowledge" if know else " own")] += min(a, seen[q["key"]])
                    seen[q["key"]] = max(a, seen.get(q["key"], 0))
                    if q["z"] is not None:
                        c["z calls"] += 1; c["z found"] += q["found"]
                        c[q["tag"] + " calls"] += 1; c[q["tag"] + " found"] += q["found"]
                        if q["syn"] is not None:
                            c[f"values already in own terms, {q['syn']} ops"] += a
                        if q["sizes"]:                                  # work on terms without the knowledge leaf
                            n, b, m = q["sizes"], q["base"], q["m"]; left = a; own = 0.0
                            for s in range(1, len(b) + 1):
                                if s > len(n) or left <= 0:
                                    break
                                w = level_work(n, s, m); part = min(1.0, left / w) if w else 0
                                own += part * level_work(b, s, m); left -= w
                            c["no-knowledge terms rebuilt (" + q["tag"] + ")"] += int(own)
                rows.append({"id": t["id"], "s": t["struct"], "p": [v for _, v in t["predictions"]] if t["struct"] else None, "a": t["apps"], "act": t["active"], "u": t["used"], "c": dict(c)})
            res[f"{name} x{f:g}"] = rows
            print(stream, name, f, "wall", round(time.time() - t0, 1), flush=True)
    json.dump(res, open(os.path.join(OUT, f"ledger_{stream}.json"), "w"))


# ---------------------------------------------------------------- demand matching (probe)
import ctypes, subprocess
from nsub import supply
from nsub.apply import ev
_M = None
NEED = collections.Counter()


def tool():
    global _M
    if _M is None:
        h = hashlib.sha256(open(os.path.join(HERE, "l3pc_match.c"), "rb").read() + open(os.path.join(HERE, "l3pc_enum.c"), "rb").read()).hexdigest()[:12]
        so = f"/tmp/l3pc_match_{h}.so"
        if not os.path.exists(so):
            subprocess.run(["gcc", "-O3", "-march=native", "-fno-math-errno", "-ffp-contract=off", "-shared", "-fPIC", "-o", so + f".{os.getpid()}", os.path.join(HERE, "l3pc_match.c"), "-lm"], check=True)
            os.replace(so + f".{os.getpid()}", so)
        _M = ctypes.CDLL(so)
        _M.enum_first.argtypes = F._L.enum_first.argtypes
        P = ctypes.POINTER
        _M.nullcode.argtypes = [ctypes.c_int, ctypes.c_int, P(F._D), P(F._D), P(F._I64), ctypes.c_int]; _M.nullcode.restype = ctypes.c_double
        _M.match.argtypes = [ctypes.c_int, ctypes.c_int, P(F._D), P(F._D), P(F._I64), ctypes.c_int, ctypes.c_int, ctypes.c_int, P(F._I64), P(ctypes.c_int), P(ctypes.c_int), P(F._I32)]
    return _M


PARTS, ZCAP, THETA, NEAR_TERMS = 3, None, None, [0]
INFO = []
show_t = lambda st: S.show(st)


def near(m, zs, lv, yv, zv, ctx):
    """bits of the target written as its best approximation by a small own term or an offered vector, plus the differences"""
    ap, st, ck, cut, sz, nl, out = F._I64(0), F._I64(0), F._I64(0), ctypes.c_int(0), (F._I64 * 64)(), ctypes.c_int(0), (F._I32 * 4096)()
    far = (F._D * m)(*[-1.0] * m)                          # a target no term can have, so that levels 0..2 are all built
    _M.enum_first(4, m, lv, far, -1, 3, 0, 0.0, 1.0, ctypes.byref(ap), out, 4096, ctypes.byref(st), ctypes.byref(ck), ctypes.byref(cut), sz, ctypes.byref(nl))
    NEAR_TERMS[0] = sum(sz[:min(3, nl.value)])
    return _M.nullcode(m, len(zs), zv, yv, sz, nl.value)


def null_length(ys, base, zs):
    """bits to write the target without the answer: the best simple predictor among 0, x, r1..r3 and the offered vectors, and
    the signed differences from it in the substrate's own integer code (dl)"""
    from nsub.sem import NatAR58
    vb = NatAR58.vbits; best = None
    for p in [(0,) * len(ys)] + list(base.values()) + [z for _, z in zs]:
        l = sum(vb(2 * (y - q) if y >= q else 2 * (q - y) - 1) for y, q in zip(ys, p))
        best = l if best is None or l < best else best
    import math
    return best + math.log2(5 + len(zs))


def direct_need(tab, lib, cids, ctx, t_end, depth, limit=None):
    """nsub.solve.direct with activation by demand. Own terms are enumerated in order of size; after size s no own term
    exists, every knowledge vector is tested against the target with the own terms of at most s-1 operations. The size
    rule is the engine's: strictly smaller replaces, ties go to the term with knowledge."""
    M = tool(); D, I64, I32 = F._D, F._I64, F._I32
    xs, ys, base = supply.observed(tab)
    if len(xs) < 5:
        return None
    m = len(ys); zs, have = [], set()
    for cid, v in supply.knowledge(lib, cids, xs, ctx):
        if min(v) < 0 or max(v) > R_BOUND:
            NEED["outside"] += 1; continue
        if v in have:
            NEED["same values"] += 1; continue
        have.add(v); zs.append((cid, v))
    assert all(min(v) >= 0 and max(v) <= R_BOUND for v in base.values()) and m <= 16
    lv = (D * (4 * m))(*[x for v in base.values() for x in v]); yv = (D * m)(*ys)
    zv = (D * max(1, len(zs) * m))(*[x for _, v in zs for x in v])
    ap, st, ck, cut, sz, nl, out = I64(0), I64(0), I64(0), ctypes.c_int(0), (I64 * 64)(), ctypes.c_int(0), (I32 * 4096)()
    mp, bo, bz, mo = I64(0), ctypes.c_int(0), ctypes.c_int(0), (I32 * 4096)()
    a0, best, size, spent, s = ctx.apps[0], None, (10 ** 6 if limit is None else limit), 0, 0
    names = ["x", "r1", "r2", "r3", "z"]
    room, extra = None, 0
    if THETA is not None:                                  # hypotheses the observations can tell apart
        nb = near(m, zs, lv, yv, zv, ctx); room = 2.0 ** max(0.0, nb - THETA); extra = (NEAR_TERMS[0] + len(zs)) * m
    while s < size:
        t_lim = t_end if room is None else min(t_end, (a0 + spent + room * m) * ctx.k)
        n = M.enum_first(4, m, lv, yv, -1, s, a0 + spent, ctx.k, t_lim, ctypes.byref(ap), out, 4096, ctypes.byref(st), ctypes.byref(ck), ctypes.byref(cut), sz, ctypes.byref(nl))
        if n < 0 or n > 4096:
            raise MemoryError("enumerator capacity")
        own = ap.value - (a0 + spent)
        if n:
            best = ("T", F._parse(out[:n], names), None); size = s
            INFO.append({"t": show_t(best), "own": True, "lv": s, "hyp": own // m, "null": null_length(ys, base, zs), "null2": near(m, zs, lv, yv, zv, ctx), "m": m, "dl": ctx.sem.dl(ys)})
            break
        if zs and s >= 1:
            lim = min(size - 1, 10 ** 6)
            if ZCAP is not None:
                lim = min(lim, ZCAP + 1)
            if room is not None:
                N = lambda l: sum(sz[:min(l + 1, nl.value)]) if l >= 0 else 0
                b_ = 0
                while b_ < s + 2 and len(zs) * (4 * N(b_) + 268 * N(b_ - 1) + (6500 if b_ + 1 >= 2 else 68)) <= room:
                    b_ += 1
                if b_ == 0 and len(zs) > room:
                    lim = 0
                lim = min(lim, b_ + 1)
            k = 0 if lim <= 0 else M.match(m, len(zs), zv, yv, sz, nl.value, lim, PARTS, ctypes.byref(mp), ctypes.byref(bo), ctypes.byref(bz), mo)
            if s <= 2:                                     # later rounds only look up more own terms: no new applications
                spent = mp.value
            if k:
                t = F._parse(mo[:k], names); cid, z = zs[bz.value]; size = bo.value + 1; best = ("T", t, cid)
                assert S.ops(t) == bo.value and tuple(ev(t, {**{q: base[q][i] for q in base}, "z": z[i]}, ctx0(ctx)) for i in range(m)) == ys, t
                NEED["matched"] += 1
                INFO.append({"t": show_t(best), "own": False, "lv": bo.value, "nz": len(zs), "sizes": list(sz[:nl.value]), "null": null_length(ys, base, zs), "null2": near(m, zs, lv, yv, zv, ctx), "m": m, "dl": ctx.sem.dl(ys)})
        if cut.value or (nl.value <= s - 1):
            break
        s += 1
    ctx.apps[0] = a0 + own + spent + extra
    st_ = ctx.stats.setdefault("need", [0, 0, 0]); st_[0] += 1; st_[1] += own; st_[2] += spent
    BYK["K" if ctx.owner is not None else "own"] += own
    if spent:
        o_ = ctx.stats.setdefault("owner", {}); o_["*"] = o_.get("*", 0) + spent
    assert limit is None or best is None or S.ssize(best) < limit
    return best


R_BOUND = 10 ** 15
BYK = collections.Counter()
_C0 = []


def ctx0(ctx):
    if not _C0:
        _C0.append(Context(Config(), "cpu"))
    return _C0[0]


def need(stream, cfg="C5S"):
    """cfg: the setting the matching is put on (C5S as first run; C5 = bounds without separation; C2c = C-4)"""
    tasks, res = FIT[stream], {}
    direct = S.direct
    for name, window in (("W30", 30), ("all kept", 10 ** 9)):
        for f in BUDGETS:
            NEED.clear(); S.direct = direct_need; t0 = time.time()
            ctx = Context(Config(**dict(R.CONFIGS[cfg], cpu=20.0 * f, window=window)), "wu", K); BYK.clear()
            with contextlib.redirect_stdout(io.StringIO()):
                out = R.run_stream(tasks, "ML", ctx)
            res[f"{name} x{f:g}"] = [{"id": t["id"], "s": t["struct"], "z": t["ssize"], "p": [v for _, v in t["predictions"]] if t["struct"] else None, "a": t["apps"], "act": t["active"], "u": t["used"], "unk": t["unknown"]} for t in out]
            res[f"{name} x{f:g} totals"] = {"need": ctx.stats["need"], "counts": dict(NEED), "applications": ctx.apps[0], "own terms under a knowledge residual": BYK["K"], "own terms elsewhere": BYK["own"]}
            print(stream, name, f, "structures", sum(t["struct"] is not None for t in out), "work %.2fG" % (sum(t["apps"] for t in out) / 1e9), dict(NEED), "wall", round(time.time() - t0, 1), flush=True)
    S.direct = direct
    json.dump(res, open(os.path.join(OUT, f"need_{stream}.json" if cfg == "C5S" else f"need_{cfg}_{stream}.json"), "w"))


def evidence(stream):
    tasks, res = FIT[stream], {}
    direct = S.direct
    for f in BUDGETS:
        INFO.clear(); S.direct = direct_need; per = []

        def probe(i, o, tab, lib, meta, active):
            if i:
                per.append(list(INFO))
            INFO.clear()
        ctx = Context(Config(**dict(R.CONFIGS["C5S"], cpu=20.0 * f)), "wu", K)
        with contextlib.redirect_stdout(io.StringIO()):
            out = R.run_stream(tasks, "ML", ctx, None, probe)
        per.append(list(INFO)); rows = []
        for t, inf in zip(out, per):
            r = {"id": t["id"], "s": t["struct"], "z": t["ssize"], "p": [v for _, v in t["predictions"]] if t["struct"] else None, "a": t["apps"], "unk": t["unknown"]}
            if t["struct"]:
                inner = t["struct"][t["struct"].index("T["):].rstrip("]") + "]"
                hit = [q for q in inf if q["t"] == inner or q["t"].rstrip("]") == inner.rstrip("]")]
                r["info"] = hit[-1] if hit else None
            rows.append(r)
        res[f"x{f:g}"] = rows
        print(stream, f, "answers", sum(r["s"] is not None for r in rows), "with record", sum(bool(r.get("info")) for r in rows), flush=True)
    S.direct = direct
    json.dump(res, open(os.path.join(OUT, f"evidence_{stream}.json"), "w"))


def check(stream):
    """for every task and every offered item of the C-5S stream at 20 s: does the target have a term with this item and at most
    two operations? engine: enum_first with the item as a leaf; tool: match on the item alone"""
    M = tool(); D, I64, I32 = F._D, F._I64, F._I32
    c = collections.Counter(); F.install(); S.enum_first = F.enum_first; F.USE_MEMO = False
    from nsub.sem import _U, _B

    def probe(i, o, tab, lib, meta, active):
        xs, ys, base = supply.observed(tab); m = len(ys)
        sizes, own = base_bank(hashlib.md5(repr([base[n] for n in ("x", "r1", "r2", "r3")]).encode()).hexdigest(), base, m)
        if ys in own:                                      # an own term of this size exists: the engine never gets here
            return
        lv = (D * (4 * m))(*[x for v in base.values() for x in v]); yv = (D * m)(*ys)
        ap, st, ck, cut, sz, nl, out = I64(0), I64(0), I64(0), ctypes.c_int(0), (I64 * 64)(), ctypes.c_int(0), (I32 * 4096)()
        mp, bo, bz = I64(0), ctypes.c_int(0), ctypes.c_int(0)
        for cid, z in supply.knowledge(lib, active, xs, CHK[0]):
            t = F.enum_first(dict(base, z=z), ys, Context(Config(**dict(R.CONFIGS["C5S"], cpu=1e6)), "wu", K), 1e9, 2, ["z"], "tiny")
            zv = (D * m)(*z)
            M.enum_first(4, m, lv, yv, -1, 2, 0, 0.0, 1.0, ctypes.byref(ap), out, 4096, ctypes.byref(st), ctypes.byref(ck), ctypes.byref(cut), sz, ctypes.byref(nl))
            k = M.match(m, 1, zv, yv, sz, nl.value, 3, 1, ctypes.byref(mp), ctypes.byref(bo), ctypes.byref(bz), out)
            c["items"] += 1; c["applications of the tool"] += mp.value
            c["found by both"] += t is not None and k > 0; c["found by neither"] += t is None and k == 0
            c["engine only"] += t is not None and k == 0; c["tool only"] += t is None and k > 0
            if t is not None and k > 0:
                c["same size"] += S.ops(t) == bo.value
            # inverse part against Python: the smallest z' (at most one operation) beside an own term of at most two operations
            if c["items"] % 40 == 0:
                M.enum_first(4, m, lv, yv, -1, 3, 0, 0.0, 1.0, ctypes.byref(ap), out, 4096, ctypes.byref(st), ctypes.byref(ck), ctypes.byref(cut), sz, ctypes.byref(nl))
                k2 = M.match(m, 1, zv, yv, sz, nl.value, 1000, 2, ctypes.byref(mp), ctypes.byref(bo), ctypes.byref(bz), out)
                best = None; leaves = [v for v, l in own.items() if l == 0]
                zs1 = {z: 0}
                for w in [tuple(op(a) for a in z) for op in _U.values()] + [tuple(op(p, q) for p, q in zip(*pr)) for op in _B.values() for l in leaves + [z] for pr in ((z, l), (l, z))]:
                    if None not in w and max(w) <= R_BOUND:
                        zs1.setdefault(w, 1)
                for w, d in zs1.items():
                    for b in (tuple(y - q for y, q in zip(ys, w)), tuple(q - y for y, q in zip(ys, w)) if min(ys) > 0 else (-1,), tuple(y + q for y, q in zip(ys, w)) if min(ys) > 0 else (-1,),
                              tuple(y // q if q and y % q == 0 else -1 for y, q in zip(ys, w))):
                        if min(b) >= 0 and b in own:
                            best = min(best if best is not None else 99, d + 1 + own[b])
                c["inverse checks"] += 1; c["inverse same"] += (best == (bo.value if k2 else None))
    CHK[:] = [Context(Config(), "cpu")]
    ctx = Context(Config(**dict(R.CONFIGS["C5S"], cpu=20.0)), "wu", K)
    with contextlib.redirect_stdout(io.StringIO()):
        R.run_stream(FIT[stream], "ML", ctx, None, probe)
    print(stream, dict(c), flush=True)


CHK = []


def limits(stream):
    global ZCAP, THETA
    tasks, res, direct = FIT[stream], {}, S.direct
    for name, zc, th in (("ops<=2", 2, None), ("ops<=3", 3, None), ("ops<=4", 4, None), ("margin 0", None, 0), ("margin 5", None, 5), ("margin 10", None, 10)):
        for f in BUDGETS:
            ZCAP, THETA = zc, th; S.direct = direct_need; INFO.clear()
            ctx = Context(Config(**dict(R.CONFIGS["C5S"], cpu=20.0 * f)), "wu", K)
            with contextlib.redirect_stdout(io.StringIO()):
                out = R.run_stream(tasks, "ML", ctx)
            res[f"{name} x{f:g}"] = [{"id": t["id"], "s": t["struct"], "z": t["ssize"], "p": [v for _, v in t["predictions"]] if t["struct"] else None, "a": t["apps"], "act": t["active"], "u": t["used"], "unk": t["unknown"]} for t in out]
        print(stream, name, [sum(t["s"] is not None for t in res[f"{name} x{f:g}"]) for f in BUDGETS], flush=True)
    ZCAP = THETA = None; S.direct = direct
    json.dump(res, open(os.path.join(OUT, f"limits_{stream}.json"), "w"))


if __name__ == "__main__":
    {"ledger": ledger, "need": need, "evidence": evidence, "limits": limits, "check": check}[sys.argv[1]](*sys.argv[2:])
