"""Independent test of the separation contract (results/L3/SEP_CONTRACT.md) -- engine side. Reads only fit terms and judged
indices (sep_fit.json, through nsub.run.fit_view); never the hidden terms. The engine is nsub; the enumerations of the
work-unit mode are executed by the verified measurement tool l3pc_fast (same terms, same work counts).
  run <stream>     six arms x five budgets, plus per task
                     same state   C-4 and C-5 from the state of the C-4 stream (current-task effect, tables formed)
                     only used    the arm again with just the concepts its answer used (hindsight; recorded, not judged)
                     without kept C-5S again without the tables kept by separation
                   and, for every task whose predictions differ between C-4 and another arm at a judged budget, the cause
                   cells at five jittered budgets (contract section 6)
  gate <stream> <n>  C-4 and C-5S by the Python enumerator and by the tool: structures, predictions, work, call traces
  pilot <stream>   the same as run, on a used development stream (for checking this program)"""
import contextlib, hashlib, io, json, os, resource, sys, time
OPENED = set()
sys.addaudithook(lambda ev, a: OPENED.add(str(a[0])) if ev == "open" else None)
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results/L3/sep/runs")
import l3pc_fast
from nsub import run as R
from nsub.ctx import Config, Context
from nsub.solve import solve, show, ssize, uses
K = json.load(open(os.path.join(HERE, "results/L3/phaseB/ar58/calibration.json")))["k_cpu_per_application"]
ARMS = {"C-4": ("C2c", "ML"), "C-5": ("C5", "ML"), "C-4S": ("C4S", "ML"), "C-5S": ("C5S", "ML"), "RESET-4": ("C2c", "MLRESET"), "RESET-5": ("C5", "MLRESET")}
BUDGETS, JUDGED, JITTER = (4, 1, 0.5, 0.15, 0.05), (1, 4), (0.8, 0.9, 1.0, 1.1, 1.25)


def context(cfg, f):
    return Context(Config(**dict(R.CONFIGS[cfg], cpu=20.0 * f)), "wu", K)


def reach(fns):
    seen, st = {}, list(fns)
    while st:
        f = st.pop()
        if id(f) in seen:
            continue
        seen[id(f)] = f
        st.extend(f.deps.values())
        if f.struct[0] == "R":
            st.append(f.sub)
    return list(seen.values())


@contextlib.contextmanager
def borrowed(fns, ctx):
    """evaluate knowledge under another counter and leave no trace: counters, computed values and tops are put back"""
    fs = reach(fns); old = [(f.ctx, dict(f.pred), f.top) for f in fs]
    for f in fs:
        f.ctx = ctx
    try:
        yield
    finally:
        for f, (c, p, t) in zip(fs, old):
            f.ctx, f.pred, f.top = c, p, t


SIG = {}


def sig(f):
    """identity of a knowledge item: observed table, structure, and the items it refers to"""
    if id(f) not in SIG:
        d = [f.struct[0], repr(f.struct[1]), sorted(f.obs.items()), [sig(f.deps[c]) for c in f.deps]] + ([sig(f.sub)] if f.struct[0] == "R" else [])
        SIG[id(f)] = (hashlib.md5(repr(d).encode()).hexdigest()[:12], f)
    return SIG[id(f)][0]


def tab_hash(r):
    return hashlib.md5(repr(sorted(r.items())).encode()).hexdigest()[:10]


def table(o):
    return {o["offset"] + j: v for j, v in enumerate(o["fit"])}


def attempt(o, items, cfg, f, tables=False):
    """one task from a given list of (name, function), in that order"""
    ctx = context(cfg, f); lib = dict(items)
    assert len(lib) == len(items)
    with borrowed(lib.values(), ctx):
        formed, events, pred, unk = [], [], None, None
        try:
            s = solve(table(o), lib, list(lib), 0, "ML", ctx.now() + ctx.cfg.cpu, formed, ctx, None, events)
            apps = ctx.apps[0]
            if s is not None:
                fn = R.build_fn(table(o), s, lib, ctx); pred = [fn(n) for n in o["judged_idx"]]
        except MemoryError:
            s, pred, apps, unk, formed, events = None, None, ctx.apps[0], "memory", [], []
    r = {"s": show(s) if s else None, "z": ssize(s) if s else None, "p": pred, "a": apps, "u": sorted(uses(s)) if s else []}
    if unk:
        r["unk"] = unk
    if tables:
        r["F0"] = sorted(tab_hash(t) for t, _ in formed)
        r["E"] = sorted(set(r["F0"]) | {tab_hash(t) for t, _ in R.event_tables(events, formed)})
    return r


def compact(t):
    return {"id": t["id"], "s": t["struct"], "z": t["ssize"], "p": [v for _, v in t["predictions"]] if t["struct"] else None, "a": t["apps"],
            "k": t["knowledge_apps"], "ua": t["used_apps"], "act": t["active"], "sup": t["supplied"], "u": t["used"], "imp": t["improvements"],
            "nf": t["formed"], "ne": t["event_tables"], "unk": t["unknown"]}


def one_run(stream, tasks, arm, f, states):
    cfg, eng = ARMS[arm]; ctx = context(cfg, f); aud, probes = {}, []

    def probe(i, o, tab, lib, meta, active):
        items = [(c, lib[c]) for c in active]
        if f in JUDGED and arm in ("C-4", "C-5", "C-4S", "C-5S"):
            states[arm, f].append((items, [(c, lib[c]) for c in lib if c not in set(active)] if arm == "C-4" else None))
        p = {}
        if arm == "C-4":
            p["C-4"], p["C-5"] = attempt(o, items, "C2c", f, True), attempt(o, items, "C5", f, True)
        if arm in ("C-4", "C-5S") and f == 1:
            me = p["C-4"] if arm == "C-4" else attempt(o, items, cfg, f)
            if me["u"]:
                p["only used"] = attempt(o, [x for x in items if x[0] in set(me["u"])], cfg, f)
        if arm == "C-5S" and f in JUDGED and any(c[0] == "X" for c in active):
            p["without kept"] = attempt(o, [x for x in items if x[0][0] != "X"], cfg, f)
        probes.append(p)
    t0 = time.process_time()
    with contextlib.redirect_stdout(io.StringIO()):
        out = R.run_stream(tasks, eng, ctx, aud, probe if eng == "ML" else None)
    lib, meta = aud["lib"], aud["meta"]
    items = [] if eng == "MLRESET" else [
        {"n": c, "kind": m["kind"], "depth": m["depth"], "entries": len(lib[c].obs), "bytes": len(json.dumps([sorted(lib[c].obs.items()), repr(lib[c].struct[:3] if lib[c].struct[0] == "T" else lib[c].struct[:3])])),
         "active": m["active_tasks"], "supplied": m["supplied_tasks"], "apps": m["apps"], "used_by": sorted(m["used_by"]), "promoted": m["promoted"]} for c, m in meta.items()]
    return {"stream": stream, "arm": arm, "factor": f, "tasks": [compact(t) for t in out], "items": items, "probes": probes if eng == "ML" else None,
            "totals": {"applications": ctx.apps[0], "task_applications": sum(t["apps"] for t in out), "per_tag": {t: v[:2] for t, v in ctx.stats["per_tag"].items()},
                       "knowledge_evaluation": {k: v[:2] for k, v in ctx.stats.get("supply", {}).items()}, "bnb": ctx.stats.get("bnb", {}),
                       "observation_reads": ctx.stats.get("observation_reads", 0), "verification_reads": ctx.stats.get("verification_queries", 0), "queries": 0,
                       "unknown": sum(1 for t in out if t["unknown"]), "analysis_cpu": round(time.process_time() - t0, 2)}}


def causes(tasks, runs, states, pos):
    """cells for every task whose predictions differ between C-4 and another arm at a judged budget (no verdict is known here)"""
    res = []
    order = lambda n: (pos[n[1:].split("_")[0]], {"L": 0, "X": 1, "F": 2}[n[0]], n)
    for f in JUDGED:
        base = runs["C-4", f]["tasks"]
        for arm in ("C-5", "C-4S", "C-5S"):
            cfg = ARMS[arm][0]
            for i, (x, y) in enumerate(zip(base, runs[arm, f]["tasks"])):
                if x["p"] == y["p"]:
                    continue
                o = tasks[i]; (s4, rest), (sx, _) = states["C-4", f][i], states[arm, f][i]
                k4, kx = {sig(g) for _, g in s4}, {sig(g) for _, g in sx}
                common = [z for z in s4 if sig(z[1]) in kx]
                missing, added = [z for z in s4 if sig(z[1]) not in kx], [z for z in sx if sig(z[1]) not in k4]
                union = [("a:" + n, g) for n, g in sx if sig(g) not in k4]
                union = sorted([(n, g) for n, g in s4] + union, key=lambda z: order(z[0][2:] if z[0][:2] == "a:" else z[0]))
                rng = sorted(rest, key=lambda z: hashlib.md5((z[0] + o["id"]).encode()).hexdigest())[:len(added)]
                cells = {"S4/C-4": (s4, "C2c"), "S4/arm": (s4, cfg), "SX/arm": (sx, cfg), "SX/C-4": (sx, "C2c"), "common/arm": (common, cfg), "union/arm": (union, cfg)}
                if added and len(rng) == len(added):
                    cells["S4+unrelated/arm"] = (sorted(s4 + rng, key=lambda z: order(z[0])), cfg)
                if arm == "C-5S" and any(n[0] == "X" for n, _ in sx):
                    cells["SX without kept/arm"] = ([z for z in sx if z[0][0] != "X"], cfg)
                r = {"i": i, "id": o["id"], "arm": arm, "factor": f, "missing": [n for n, _ in missing], "added": [n for n, _ in added], "active": [len(s4), len(sx)], "cells": {}}
                for name, (items, c) in cells.items():
                    r["cells"][name] = []
                    for j in JITTER:
                        q = attempt(o, items, c, f * j); r["cells"][name].append({"p": q["p"], "u": q["u"], "a": q["a"]})
                res.append(r)
    return res


def run(stream, tasks=None, out=OUT):
    os.makedirs(out, exist_ok=True); l3pc_fast.install()
    tasks = R.fit_view(stream) if tasks is None else tasks
    runs, states = {}, {(a, f): [] for a in ARMS for f in JUDGED}
    dst = os.path.join(out, f"{stream}.json")
    for f in BUDGETS:
        for arm in ARMS:
            c0 = time.time(); runs[arm, f] = one_run(stream, tasks, arm, f, states)
            t = runs[arm, f]["tasks"]
            print(f"{stream} x{f:g} {arm:8s} structures {sum(x['s'] is not None for x in t)}/{len(t)} work {runs[arm, f]['totals']['task_applications'] / 1e9:.2f}G "
                  f"tables {sum(x['nf'] + x['ne'] for x in t)} wall {time.time() - c0:.0f}s rss {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024}MB", flush=True)
    c0 = time.time(); pos = {o["id"]: i for i, o in enumerate(tasks)}
    ca = causes(tasks, runs, states, pos)
    print(f"{stream} causes {len(ca)} cells wall {time.time() - c0:.0f}s tool {l3pc_fast.STATS}", flush=True)
    json.dump({"stream": stream, "budgets": BUDGETS, "judged": JUDGED, "jitter": JITTER, "k": K, "runs": [runs[a, f] for f in BUDGETS for a in ARMS], "causes": ca,
               "tool": l3pc_fast.STATS, "maxrss_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024,
               "opened": sorted(x for x in OPENED if "/results/" in x or "/oeis" in x)}, open(dst + ".part", "w"))
    os.replace(dst + ".part", dst)
    print("DONE", stream, flush=True)


def gate(stream, n):
    tasks = R.fit_view(stream)[:int(n)]; got = {}
    for how in ("python", "tool"):
        if how == "tool":
            l3pc_fast.install()
        for arm in ("C-4", "C-5S"):
            ctx = context(ARMS[arm][0], 1)
            with contextlib.redirect_stdout(io.StringIO()):
                t = R.run_stream(tasks, "ML", ctx)
            for x in t:
                x.pop("cpu")
            got[how, arm] = json.loads(json.dumps(t))
    for arm in ("C-4", "C-5S"):
        a, b = got["python", arm], got["tool", arm]
        print(json.dumps({"stream": stream, "arm": arm, "tasks": len(a), "identical": sum(x == y for x, y in zip(a, b)), "calls": sum(len(x["calls"]) for x in a),
                          "work": [sum(x["apps"] for x in a), sum(x["apps"] for x in b)]}), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(sys.argv[2])
    elif sys.argv[1] == "gate":
        gate(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "pilot":
        s = sys.argv[2]
        run(s, json.load(open(os.path.join(HERE, "results/L3/phaseC/sep/dev_fit.json")))[s], os.path.join(HERE, "results/L3/sep/pilot"))
