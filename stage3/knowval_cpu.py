"""KNOWVAL real CPU (results/L3/KNOWVAL_CONTRACT.md section 6): nsub in CPU mode with its own Python enumerator (never the C tool).
Tasks: 30 per LINK stream, drawn with a fixed seed from all positions, no label or result used. State: the C-4 stream at 20 s
equivalent work (deterministic), written once by 'state' as plain data. The timing process ('one') loads nsub only: the C tool is never
in it (its mappings would count against the memory cap). Every timed solve starts from freshly built knowledge without computed values.
Arms NONE, OWN, SHADOW1 of a task run back to back; their order rotates with task and repeat. Address space is capped at 3 GiB.
Nothing else heavy may run at the same time.
  python3 knowval_cpu.py run <main|dev> <outdir> [seconds] [tasks]    2 workers, 3 repeats; finished files are skipped
  python3 knowval_cpu.py judge <main|dev> <outdir>"""
import collections, concurrent.futures as cf, contextlib, gc, io, json, os, random, resource, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); REP, ARMS, CFG = (1, 2, 3), ("NONE", "OWN", "SHADOW1"), "C2c"
STREAMS = {"main": ("LINK1", "LINK2", "LINK3", "LINK4", "LINK5"), "dev": ("REL", "REL59", "HID59")}


def plain(f):
    """a knowledge item as data: observed table, structure, dependencies"""
    k, x, cid = f.struct[:3]
    return {"obs": sorted(f.obs.items()), "k": k, "x": x, "cid": cid, "deps": {c: plain(g) for c, g in f.deps.items()}, "sub": plain(f.sub) if k == "R" else None}


def state(kind, s, outdir, n):
    import knowval_test as K, l3pc_fast, l3pc_sep_test as T
    from nsub import run as R
    tasks = K.view(s); pick = set(random.Random(f"KNOWVAL-CPU|{s}").sample([o["id"] for o in tasks], int(n))); cache, rows = {}, []

    def probe(i, o, tab, lib, meta, active):
        l3pc_fast.MEMO.clear()
        if o["id"] not in pick: return
        sh = []
        for c in active:
            with T.borrowed([lib[c]], K.Q): h = K.shadow(c, lib[c], 0, cache)
            if h is not None: sh.append([c, plain(h)])
        rows.append({"i": i, "o": o, "NONE": [], "OWN": [[c, plain(lib[c])] for c in active], "SHADOW1": sh})
    with contextlib.redirect_stdout(io.StringIO()): R.run_stream(tasks, "ML", T.context(CFG, 1), None, probe)
    json.dump({"k": T.K, "rows": rows}, open(os.path.join(outdir, f"STATE_{s}.json"), "w")); print("state", s, len(rows), flush=True)


def one(kind, s, rep, outdir, sec, n):
    from nsub.apply import Fn
    from nsub.ctx import Config, Context
    from nsub.run import CONFIGS, build_fn
    from nsub.solve import show, solve
    assert not any(m.startswith(("l3pc", "knowval_test")) for m in sys.modules)
    rep = int(rep); cap = 3 * 2 ** 30; resource.setrlimit(resource.RLIMIT_AS, (cap, cap)); tup = lambda t: t if isinstance(t, str) else tuple(tup(x) for x in t)

    def make(d, ctx):
        deps = {c: make(g, ctx) for c, g in d["deps"].items()}; obs = {int(k): v for k, v in d["obs"]}
        return Fn(obs, ("T", tup(d["x"]), d["cid"]) if d["k"] == "T" else ("R", d["x"], d["cid"], make(d["sub"], ctx)), deps, ctx)
    rows = []
    for x in json.load(open(os.path.join(outdir, f"STATE_{s}.json")))["rows"]:
        o = x["o"]; k = (x["i"] + rep) % 3; row = {"i": x["i"], "id": o["id"], "n": len(x["OWN"]), "order": k}; tab = {o["offset"] + j: v for j, v in enumerate(o["fit"])}
        for a in ARMS[k:] + ARMS[:k]:
            ctx = Context(Config(**dict(CONFIGS[CFG], cpu=float(sec))), "cpu"); lib = {c: make(d, ctx) for c, d in x[a]}; gc.collect(); st = pred = unk = None; c0 = time.process_time()
            try:
                st = solve(tab, lib, list(lib), 0, "ML", ctx.now() + ctx.cfg.cpu, [], ctx, None, [])
                if st is not None:
                    fn = build_fn(tab, st, lib, ctx); pred = [fn(m) for m in o["judged_idx"]]
            except MemoryError:
                st = pred = None; unk = "memory"
            cpu = time.process_time() - c0; ctx.end_task(); row[a] = {"s": show(st) if st else None, "p": pred, "cpu": cpu, "unk": unk}; st = lib = ctx = None
        rows.append(row)
    p = os.path.join(outdir, f"CPU_{s}_r{rep}.json"); json.dump({"stream": s, "repeat": rep, "seconds": float(sec), "rows": rows, "maxrss_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024}, open(p + ".part", "w")); os.replace(p + ".part", p)
    print(s, rep, "done", len(rows), flush=True)


def run(kind, outdir, sec="20", n="30"):
    os.makedirs(outdir, exist_ok=True)
    def unit(x):
        s, r = x; p = os.path.join(outdir, f"CPU_{s}_r{r}")
        if os.path.exists(p + ".json"): return
        if os.path.exists(p + ".log"):
            k = 1
            while os.path.exists(f"{p}_interrupted{k}.log"): k += 1
            os.rename(p + ".log", f"{p}_interrupted{k}.log")
        with open(p + ".log", "w") as h:
            c = subprocess.run([sys.executable, os.path.abspath(__file__), "one", kind, s, str(r), outdir, sec, n], cwd=HERE, stdout=h, stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONHASHSEED="0"))
        print(s, r, "exit", c.returncode, flush=True)
    for s in STREAMS[kind]:
        if not os.path.exists(os.path.join(outdir, f"STATE_{s}.json")): subprocess.run([sys.executable, os.path.abspath(__file__), "state", kind, s, outdir, n], cwd=HERE, check=True, env=dict(os.environ, PYTHONHASHSEED="0"))
    with cf.ThreadPoolExecutor(2) as ex: list(ex.map(unit, [(s, r) for r in REP for s in STREAMS[kind]]))


def judge(kind, outdir):
    import knowval_judge as J
    TT = J.terms(kind); X = collections.defaultdict(lambda: collections.defaultdict(list)); cpu = collections.Counter()
    for s in STREAMS[kind]:
        for r in REP:
            for x in json.load(open(os.path.join(outdir, f"CPU_{s}_r{r}.json")))["rows"]:
                for a in ARMS:
                    z = x[a]; v = "?" if z.get("unk") else "-" if z["p"] is None else "Y" if z["p"] == TT[s][x["id"]][16:30] else "W"; X[s, x["id"]][a].append((v, z["cpu"])); cpu[a, r] += z["cpu"]
    P = {s: J.comps(TT[s], J.shared(TT[s])) for s in STREAMS[kind]}; cl = collections.defaultdict(lambda: [0.0] * 3)
    for (s, i), v in X.items():
        for j, a in enumerate(ARMS): cl[s, P[s][i]][j] += sum(c for _, c in v[a]) / len(REP)
    t = [sum(c[j] for c in cl.values()) for j in range(3)]; ci = J.boot(cl, {"own/none": lambda t: t[1] / t[0], "own/shadow": lambda t: t[1] / t[2]}); sig = lambda v, a: "".join(q for q, _ in v[a])
    out = {"tasks": len(X), "CPU s by repeat": {a: [round(cpu[a, r], 1) for r in REP] for a in ARMS}, "own/none": round(t[1] / t[0], 4), "CI own/none": J.CI(ci["own/none"]), "own/shadow": round(t[1] / t[2], 4), "CI own/shadow": J.CI(ci["own/shadow"]),
           "solved by repeat": {a: [sum(v[a][k][0] == "Y" for v in X.values()) for k in range(3)] for a in ARMS}, "wrong by repeat": {a: [sum(v[a][k][0] == "W" for v in X.values()) for k in range(3)] for a in ARMS},
           "max RSS MB": max(json.load(open(os.path.join(outdir, f"CPU_{s}_r{r}.json")))["maxrss_mb"] for s in STREAMS[kind] for r in REP), "unknown": sum(q == "?" for v in X.values() for a in ARMS for q, _ in v[a]), "largest spread between repeats": round(max(max(cpu[a, r] for r in REP) / min(cpu[a, r] for r in REP) for a in ARMS), 4),
           "tasks whose result changed between repeats": {f"{s} {i}": {a: sig(v, a) for a in ARMS} for (s, i), v in X.items() if any(len(set(sig(v, a))) > 1 for a in ARMS)}}
    json.dump(out, open(os.path.join(outdir, "cpu_judgment.json"), "w"), indent=1, ensure_ascii=False)
    for k, v in out.items(): print(k, json.dumps(v, ensure_ascii=False))


if __name__ == "__main__":
    {"run": run, "state": state, "one": one, "judge": judge}[sys.argv[1]](*sys.argv[2:])
