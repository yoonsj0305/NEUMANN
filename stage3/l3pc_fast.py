"""Measurement tool for work-unit (deterministic) analysis: runs the unchanged nsub solver with its enumerator replaced, in
this process only, by the equivalent C executor l3pc_enum.c. Logical work (operation applications), the found terms and
the deadline behaviour are those of nsub.search._fresh; only the CPU time of the analysis changes. It is an instrument,
not an engine and not an efficiency result. Nothing in nsub is modified.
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
_D, _I64, _I32 = ctypes.c_double, ctypes.c_int64, ctypes.c_int32
_L.enum_first.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.POINTER(_D), ctypes.POINTER(_D), ctypes.c_int, ctypes.c_int, _I64, _D, _D,
                          ctypes.POINTER(_I64), ctypes.POINTER(_I32), ctypes.c_int, ctypes.POINTER(_I64)]
from nsub import solve as S, search as Q
from nsub.sem import _U, _B, BOUND
OPS = list(_U) + list(_B)
_OUT, _AP, _ST = (_I32 * 4096)(), _I64(0), _I64(0)
STATS = {"calls": 0, "stored": 0, "stored_max": 0, "fallback": 0}


def _parse(tok, names):
    pos = [0]

    def rd():
        o = tok[pos[0]]; pos[0] += 1
        if o >= 100:
            return names[o - 100]
        return (OPS[o], rd()) if o < 5 else (OPS[o], rd(), rd())
    return rd()


def enum_first(leaves, ys, ctx, t_end, max_ops=None, need=(), tag="main", depth=0):
    a0, c0 = ctx.apps[0], time.process_time()
    names, vs = list(leaves), list(leaves.values())
    m = len(ys)
    ok = ctx.mode == "wu" and m <= 16 and list(need) in ([], ["z"]) and all(len(v) == m and min(v) >= 0 and max(v) <= BOUND for v in vs) and ctx.cfg.skip_bound
    if not ok:
        STATS["fallback"] += 1
        return Q.enum_first(leaves, ys, ctx, t_end, max_ops, need, tag, depth)
    flat = [x for v in vs for x in v]
    n = _L.enum_first(len(vs), m, (_D * len(flat))(*flat), (_D * m)(*ys), names.index("z") if need else -1, -1 if max_ops is None else max_ops,
                      ctx.apps[0], ctx.k, t_end, ctypes.byref(_AP), _OUT, 4096, ctypes.byref(_ST))
    if n < 0 or n > 4096:
        raise RuntimeError("enumerator capacity")
    ctx.apps[0] = _AP.value
    STATS["calls"] += 1; STATS["stored"] += _ST.value; STATS["stored_max"] = max(STATS["stored_max"], _ST.value)
    r = _parse(_OUT[:n], names) if n else None
    Q._record(ctx, tag, depth, leaves, ys, max_ops, need, r, a0, c0)
    return r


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
