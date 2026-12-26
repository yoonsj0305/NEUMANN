"""C-5 failure diagnosis (registered in PHASEC_CONTRACT.md; not a judgment; nsub unchanged).
stream <stream> <config> <factor> <out>   deterministic work-unit run with the budget multiplied by factor
swap <factor> [solve_factor]               D3/D3b: A008488 solved from four knowledge states
budget <factors...>                       D4: A008487 under the C-4 setting at growing budgets"""
import contextlib, io, json, resource, sys, time
from nsub.ctx import Config, Context
from nsub import run as R
from nsub.solve import solve, show, ssize
K = json.load(open("results/L3/phaseB/ar58/calibration.json"))["k_cpu_per_application"]


def ctx_for(cfg, f):
    return Context(Config(**dict(R.CONFIGS[cfg], cpu=20.0 * f)), "wu", K)


def cap():
    c = 3 * 2 ** 30; resource.setrlimit(resource.RLIMIT_AS, (c, c))


def stream(s, cfg, f, out):
    cap(); ctx = ctx_for(cfg, float(f)); c0 = time.process_time()
    tasks = R.run_stream(R.fit_view(s), "ML", ctx)
    json.dump({"engine": f"nsub {cfg} x{f}", "stream": s, "arm": "ML", "mode": "wu", "k": K, "tasks": tasks,
               "totals": {"process_cpu": round(time.process_time() - c0, 2), "applications": ctx.apps[0], "bnb": ctx.stats.get("bnb", {}),
                          "maxrss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)}}, open(out, "w"))


def rebind(f, ctx):
    f.ctx = ctx
    if f.struct[0] == "R":
        rebind(f.sub, ctx)
    for d in f.deps.values():
        rebind(d, ctx)


def swap(f, g=None):
    f = float(f); g = float(g) if g else f; view = R.fit_view("REL"); n = [o["id"] for o in view].index("A008488"); o = view[n]
    tab = {o["offset"] + j: v for j, v in enumerate(o["fit"])}
    st = {}
    for cfg in ("C2c", "C5"):
        ctx = ctx_for(cfg, f); aud = {}
        with contextlib.redirect_stdout(io.StringIO()):
            R.run_stream(view[:n], "ML", ctx, aud)
        st[cfg] = (dict(aud["lib"]), {c: dict(m) for c, m in aud["meta"].items()})
    KEYS = lambda lib: [c for c in lib if c == "LA008487" or c.startswith("FA008487_")]
    res = {"factor": f, "knowledge_A008487": {c: {k: [show_fn(st[c][0][k]), [st[c][0][k](x) for x in range(1, 9)]] for k in KEYS(st[c][0])} for c in st}}
    for name, base, donor in (("C4 state", "C2c", None), ("C5 state", "C5", None), ("C5 state + C4 A008487 knowledge", "C5", "C2c"), ("C4 state + C5 A008487 knowledge", "C2c", "C5")):
        for engine in ("C2c", "C5"):
            lib, meta = dict(st[base][0]), st[base][1]
            if donor:
                order = [k for k in lib]
                new = {k: st[donor][0][k] for k in KEYS(st[donor][0])}
                lib = {k: (new[k] if k in new else lib[k]) for k in order}
            ctx = ctx_for(engine, g)
            for fn in lib.values():
                rebind(fn, ctx)
            act = [c for c in lib if meta[c]["promoted"] or n - meta[c]["last"] <= ctx.cfg.window]
            s = solve(tab, lib, act, 0, "ML", ctx.now() + ctx.cfg.cpu, [], ctx)
            res[f"{name} | engine {engine}"] = [show(s) if s else None, ctx.apps[0]]
            print(name, engine, show(s) if s else None, ctx.apps[0], flush=True)
    json.dump(res, open(f"results/L3/phaseC/c5_diag_swap_x{f}" + (f"_solve{g}" if g != f else "") + ".json", "w"), indent=1)


def budget(*factors):
    """D4: A008487 solved by the C-4 setting (no bounds) at growing budgets from one C-4 knowledge state (1.5x)"""
    view = R.fit_view("REL"); n = [o["id"] for o in view].index("A008487"); o = view[n]
    tab = {o["offset"] + j: v for j, v in enumerate(o["fit"])}
    ctx = ctx_for("C2c", 1.5); aud = {}
    with contextlib.redirect_stdout(io.StringIO()):
        R.run_stream(view[:n], "ML", ctx, aud)
    lib, meta = dict(aud["lib"]), {c: dict(m) for c, m in aud["meta"].items()}
    act = [c for c in lib if meta[c]["promoted"] or n - meta[c]["last"] <= ctx.cfg.window]
    res = {}
    for engine, fs in (("C2c", [float(x) for x in factors]), ("C5", [1.0])):
        for f in fs:
            c = ctx_for(engine, f)
            for fn in lib.values():
                rebind(fn, c)
            formed = []
            s = solve(tab, lib, act, 0, "ML", c.now() + c.cfg.cpu, formed, c)
            res[f"{engine} x{f}"] = [show(s) if s else None, ssize(s) if s else None, c.apps[0], [show(st) for _, st in formed]]
            print(engine, f, res[f"{engine} x{f}"], flush=True)
    json.dump(res, open("results/L3/phaseC/c5_diag_budget_A008487.json", "w"), indent=1)


class Schedule(Config):
    """a per-task budget schedule (x20 s nominal): run_stream reads cfg.cpu exactly once per task"""
    def __init__(self, factors, **kw):
        self._f, self._i = list(factors), 0
        super().__init__(**kw)

    @property
    def cpu(self):
        f = self._f[self._i]; self._i += 1
        return 20.0 * f

    @cpu.setter
    def cpu(self, v):
        pass


def chain(name, n_low, *high):
    """D5: C-4 setting, the first n_low REL tasks at 1.5x, then the given factors for the following tasks"""
    fs = [1.5] * int(n_low) + [float(x) for x in high]
    ctx = Context(Schedule(fs, **R.CONFIGS["C2c"]), "wu", K)
    out = R.run_stream(R.fit_view("REL")[:len(fs)], "ML", ctx)
    assert ctx.cfg._i == len(fs)
    res = [[t["id"], f, t["struct"], t["ssize"], t["apps"]] for t, f in zip(out, fs)]
    json.dump({"schedule": fs, "tasks": res}, open(f"results/L3/phaseC/c5_diag_chain_{name}.json", "w"), indent=1)
    for x in res[-2:]:
        print("CHAIN", name, x, flush=True)


def show_fn(f):
    s = f.struct
    return f"T[{s[1]!r}, z={s[2]}]" if s[0] == "T" else f"R[{s[1]} {s[2]} + {show_fn(f.sub)}]"


if __name__ == "__main__":
    {"stream": stream, "swap": swap, "budget": budget, "chain": chain}[sys.argv[1]](*sys.argv[2:])
