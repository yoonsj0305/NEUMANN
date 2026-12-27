"""Measurement tool for work-unit (deterministic) analysis: runs the unchanged nsub solver with its enumerator replaced, in
this process only, by the equivalent C executor l3pc_enum.c. Logical work (operation applications), the found terms and
the deadline behaviour are those of nsub.search._fresh; only the CPU time of the analysis changes. A call that repeats an
earlier one (same leaves, target, limits) under another clock is answered from its record; its logical work is still counted
in full. It is an instrument, not an engine and not an efficiency result. Nothing in nsub is modified.
  python3 l3pc_fast.py verify <C4|C5> <stream> <arm>    replay a recorded work-unit run and compare every call
Usage as a module: import l3pc_fast; l3pc_fast.install()"""
import ctypes, hashlib, json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
SO = "/tmp/l3pc_enum_%s.so" % hashlib.sha256(open(os.path.join(HERE, "l3pc_enum.c"), "rb").read()).hexdigest()[:12]
if not os.path.exists(SO):
    subprocess.run(["gcc", "-O3", "-march=native", "-fno-math-errno", "-ffp-contract=off", "-shared", "-fPIC", "-o", SO + f".{os.getpid()}",
                    os.path.join(HERE, "l3pc_enum.c"), "-lm"], check=True)
    os.replace(SO + f".{os.getpid()}", SO)
_L = ctypes.CDLL(SO)
_D, _I64, _I32, _P = ctypes.c_double, ctypes.c_int64, ctypes.c_int32, ctypes.POINTER
_L.enum_first.argtypes = [ctypes.c_int, ctypes.c_int, _P(_D), _P(_D), ctypes.c_int, ctypes.c_int, _I64, _D, _D, _P(_I64), _P(_I32), ctypes.c_int,
                          _P(_I64), _P(_I64), _P(ctypes.c_int), _P(_I64), _P(ctypes.c_int)]
from nsub import solve as S, search as Q
from nsub.sem import _U, _B, BOUND
OPS = list(_U) + list(_B)
_OUT, _AP, _ST, _CK, _CUT, _SZ, _NL = (_I32 * 4096)(), _I64(0), _I64(0), _I64(0), ctypes.c_int(0), (_I64 * 64)(), ctypes.c_int(0)
STATS = {"calls": 0, "answered_again": 0, "stored": 0, "stored_max": 0, "fallback": 0}
MEMO = {}                      # call -> (term, applications used, applications at the last passed deadline test, cut, level sizes, m)


def _parse(tok, names):
    pos = [0]

    def rd():
        o = tok[pos[0]]; pos[0] += 1
        if o >= 100:
            return names[o - 100]
        return (OPS[o], rd()) if o < 5 else (OPS[o], rd(), rd())
    return rd()


def _first_failed_test(a0, k, t_end, sizes, m):
    """applications (from the start of the call) at the first deadline test that fails, for an enumeration with these level
    sizes: the tests stand before every outer vector (5 unary results each, then 7 results per inner vector)"""
    def seg(start, step, cnt):
        fails = lambda i: (a0 + start + i * step) * k > t_end
        if cnt == 0 or not fails(cnt - 1):
            return None
        lo, hi = 0, cnt - 1
        while lo < hi:
            mid = (lo + hi) // 2
            if fails(mid):
                hi = mid
            else:
                lo = mid + 1
        return start + lo * step
    off, s = 0, 0
    while True:
        s += 1
        if s > len(sizes):
            return None
        r = seg(off, 5 * m, sizes[s - 1])
        if r is not None:
            return r
        off += 5 * m * sizes[s - 1]
        for a in range(s):
            step = 7 * m * sizes[s - 1 - a]
            r = seg(off, step, sizes[a])
            if r is not None:
                return r
            off += step * sizes[a]


def _again(rec, a0, k, t_end):
    """(term, applications) this call would give, from an earlier record of the same call under another clock, or None if the
    earlier one stopped too early to tell"""
    r, used, chk, cut, sizes, m = rec
    if cut:
        if (a0 + used) * k > t_end:                       # stops at or before the recorded cut
            f = _first_failed_test(a0, k, t_end, sizes, m)
            return None if f is None else (None, f)
        return None
    if chk is None or not (a0 + chk) * k > t_end:         # every test up to the recorded end passes
        return r, used
    f = _first_failed_test(a0, k, t_end, sizes, m)
    return None if f is None else (None, f)


def enum_first(leaves, ys, ctx, t_end, max_ops=None, need=(), tag="main", depth=0):
    a0, c0 = ctx.apps[0], time.process_time()
    names, vs = list(leaves), list(leaves.values())
    m = len(ys)
    ok = ctx.mode == "wu" and m <= 16 and list(need) in ([], ["z"]) and all(len(v) == m and min(v) >= 0 and max(v) <= BOUND for v in vs) and ctx.cfg.skip_bound
    if not ok:
        STATS["fallback"] += 1
        return Q.enum_first(leaves, ys, ctx, t_end, max_ops, need, tag, depth)
    flat = [x for v in vs for x in v]
    lv, yv = (_D * len(flat))(*flat), (_D * m)(*ys)
    key = hashlib.blake2b(bytes(lv) + bytes(yv) + repr((names, max_ops, list(need))).encode(), digest_size=16).digest()
    got = _again(MEMO[key], a0, ctx.k, t_end) if key in MEMO else None
    if got is not None:
        STATS["answered_again"] += 1
        r = got[0]; ctx.apps[0] = a0 + got[1]
    else:
        n = _L.enum_first(len(vs), m, lv, yv, names.index("z") if need else -1, -1 if max_ops is None else max_ops, a0, ctx.k, t_end,
                          ctypes.byref(_AP), _OUT, 4096, ctypes.byref(_ST), ctypes.byref(_CK), ctypes.byref(_CUT), _SZ, ctypes.byref(_NL))
        if n < 0 or n > 4096:
            raise MemoryError("enumerator capacity")      # UNKNOWN in run_stream, as for nsub
        r = _parse(_OUT[:n], names) if n else None
        ctx.apps[0] = _AP.value
        if USE_MEMO:
            MEMO[key] = (r, _AP.value - a0, None if _CK.value < 0 else _CK.value - a0, bool(_CUT.value), tuple(_SZ[:_NL.value]), m)
        STATS["stored"] += _ST.value; STATS["stored_max"] = max(STATS["stored_max"], _ST.value)
    STATS["calls"] += 1
    Q._record(ctx, tag, depth, leaves, ys, max_ops, need, r, a0, c0)
    return r


USE_MEMO = True


def install():
    S.enum_first = enum_first


def verify(cfg, stream, arm):
    from nsub import run as R
    from nsub.ctx import Config, Context
    import contextlib, io
    install()
    ref = json.load(open(os.path.join(HERE, f"results/L3/phaseC/runs/{cfg}_{stream}_{arm}_wu.json")))
    ctx = Context(Config(**R.CONFIGS["C5" if cfg == "C5" else "C2c"]), "wu", ref["k"])
    c0 = time.process_time()
    with contextlib.redirect_stdout(io.StringIO()):
        out = R.run_stream(R.fit_view(stream), arm, ctx)
    cpu = time.process_time() - c0
    keys = ("id", "struct", "predictions", "apps", "layers", "unknown")
    same = sum(all(a[x] == b[x] for x in keys) and [list(c) for c in a["calls"]] == [list(c) for c in b["calls"]]
               for a, b in zip(json.loads(json.dumps(out)), ref["tasks"]))
    r = {"run": f"{cfg}_{stream}_{arm}", "tasks": len(out), "identical_tasks": same, "calls": sum(len(t["calls"]) for t in out),
         "applications": [ctx.apps[0], ref["totals"]["applications"]], "cpu": [round(cpu, 2), ref["totals"]["process_cpu"]], **STATS}
    print(json.dumps(r), flush=True)
    return r


if __name__ == "__main__" and sys.argv[1] == "verify":
    verify(*sys.argv[2:5])
