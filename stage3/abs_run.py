"""Engine side of the ABS study (results/L3/ABS_CONTRACT.md). Reads the shown terms only (the oracle command also reads the hidden
library and says so). Every number is logical work of the unchanged nsub solver (operation applications x k) and predictions.
  python3 abs_run.py learn  <prefix> <group>   the learners ABS, STITCH and the same stream without knowledge; snapshots at n
  python3 abs_run.py eval   <prefix> <group>   the fixed panel from clean snapshots: RESET, ABS, STITCH, STD arms and the controls
                                               SHADOW 1-3 (random concepts of the same shapes) and OTHER (what ABS learned in another world)
  python3 abs_run.py oracle <prefix> <group>   upper bound: the hidden concepts with at most two holes are given
  python3 abs_run.py law    <prefix> <group>   the official baseline C-4 (whole solutions kept as functions), stream and panel
  python3 abs_run.py long   <prefix> <E groups,comma>   record: one external learning stream of 640 problems, panels of all these groups
  python3 abs_run.py all    <prefix> <groups,comma> <workers> [learn]     every command for these groups; with "learn" only the streams
Files: results/L3/abs/<prefix>runs/<command>_<group>.json"""
import json, os, resource, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "results/L3/abs")
NS, FS, STITCH_K = (10, 20, 40, 80), (1.0, 0.5, 0.15, 0.05), json.load(open(os.path.join(HERE, "abs_config.json")))["stitch"]


def data(prefix, group):
    return json.load(open(os.path.join(OUT, f"{prefix}fit.json")))[group]


def dump(prefix, name, x):
    d = os.path.join(OUT, f"{prefix}runs"); os.makedirs(d, exist_ok=True); f = os.path.join(d, name)
    json.dump(x, open(f + ".part", "w")); os.replace(f + ".part", f)


def learners():
    import abs_lang as L
    return {"RESET": None, "ABS": L.form, "STITCH": lambda s: L.stitch(s, **STITCH_K)}


def learn(prefix, group):
    import abs_enum as E, abs_lang as L
    P = data(prefix, group)["learn"]; out = {}
    for arm, former in learners().items():
        lang, sols, rows, snaps, cpu = L.Lang(), [], [], {}, 0.0
        for i, o in enumerate(P):
            E.MEMO.clear(); r, sol = E.attempt(o, lang, 1.0); rows.append(r)
            if sol: sols.append(L.Solution(*sol))
            if i + 1 in NS and former:
                c0 = time.process_time(); lang = former(sols); cpu += time.process_time() - c0
                snaps[i + 1] = {"concepts": lang.c, "learning_cpu": round(cpu, 3), "work": sum(x["a"] for x in rows), "solutions": len(sols)}
            elif i + 1 in NS:
                snaps[i + 1] = {"concepts": [], "learning_cpu": 0.0, "work": sum(x["a"] for x in rows), "solutions": len(sols)}
        out[arm] = {"tasks": rows, "snapshots": snaps}
    dump(prefix, f"learn_{group}.json", out)


def panel(P, lang, arm="ML"):
    import abs_enum as E
    rows = []
    for o in P:
        E.MEMO.clear(); r = []
        for f in FS:
            x, _ = E.attempt(o, lang, f, arm); r.append(x)
        rows.append({"id": o["id"], "s": r[0]["s"], "p": [x["p"] for x in r], "a": [x["a"] for x in r], "unk": [x.get("unk") for x in r]})
    return rows


def other(prefix, group):
    """the world whose learned concepts serve as unrelated knowledge: the next one of the same kind; for E the synthetic world W of that number"""
    k, g = group[0], int(group[1:]); have = json.load(open(os.path.join(OUT, f"{prefix}fit.json")))
    return f"W{g}" if k == "E" else f"{k}{g + 1}" if f"{k}{g + 1}" in have else f"{k}1"


def evaluate(prefix, group):
    import abs_lang as L
    get = lambda g: json.load(open(os.path.join(OUT, f"{prefix}runs/learn_{g}.json"))); P = data(prefix, group)["eval"]; S = get(group); X = other(prefix, group); O = get(X); out = []
    E0 = L.Lang(); out.append({"arm": "RESET", "n": 0, "rows": panel(P, E0)}); out.append({"arm": "STD-RESET", "n": 0, "rows": panel(P, E0, "STD")})
    for n in NS:
        a = L.Lang([tup(c) for c in S["ABS"]["snapshots"][str(n)]["concepts"]]); s = L.Lang([tup(c) for c in S["STITCH"]["snapshots"][str(n)]["concepts"]])
        out.append({"arm": "ABS", "n": n, "rows": panel(P, a)}); out.append({"arm": "STITCH", "n": n, "rows": panel(P, s)})
        if n == max(NS):
            out.append({"arm": "STD-ABS", "n": n, "rows": panel(P, a, "STD")})
            out.append({"arm": "OTHER", "n": n, "from": X, "rows": panel(P, L.Lang([tup(c) for c in O["ABS"]["snapshots"][str(n)]["concepts"]]))})
        for j in (1, 2, 3) if n == max(NS) else (1,):
            w = L.shadow(a, f"{group}|{n}|{j}"); out.append({"arm": f"SHADOW{j}", "n": n, "concepts": w.c, "failed": sum(bool(c.get("failed")) for c in w.c), "rows": panel(P, w)})
    dump(prefix, f"eval_{group}.json", out)


def long(prefix, groups):
    import abs_enum as E, abs_lang as L
    P = json.load(open(os.path.join(OUT, "long_fit.json")))["LONG"]["learn"]; out = {"learn": {}, "panels": []}
    for arm, former in (("ABS", L.form), ("STITCH", lambda s: L.stitch(s, **STITCH_K)), ("STITCH20", lambda s: L.stitch(s, 20, STITCH_K["order"]))):
        lang, sols, w, cpu = L.Lang(), [], 0, 0.0; out["learn"][arm] = {}
        for i, o in enumerate(P):
            E.MEMO.clear(); r, sol = E.attempt(o, lang, 1.0); w += r["a"]
            if sol: sols.append(L.Solution(*sol))
            if i + 1 in (40, 80, 160, 320, 640):
                c0 = time.process_time(); lang = former(sols); cpu += time.process_time() - c0
                out["learn"][arm][i + 1] = {"concepts": lang.c, "learning_cpu": round(cpu, 2), "work": w, "solutions": len(sols)}; print(arm, i + 1, len(sols), len(lang.c), round(cpu, 1), flush=True)
                if i + 1 >= 80:
                    for g in groups.split(","): out["panels"].append({"arm": arm, "n": i + 1, "group": g, "rows": panel(data(prefix, g)["eval"], lang)})
                    if arm == "ABS":
                        s = L.shadow(lang, f"LONG|{i + 1}")
                        for g in groups.split(","): out["panels"].append({"arm": "SHADOW", "n": i + 1, "group": g, "rows": panel(data(prefix, g)["eval"], s)})
    dump(prefix, "long.json", out)


def tup(c):
    f = lambda t: t if isinstance(t, str) else tuple(f(x) for x in t)
    return {"arity": c["arity"], "body": f(c["body"])}


def oracle(prefix, group):
    import abs_lang as L
    H = json.load(open(os.path.join(OUT, f"{prefix}truth.json")))[group]["library"]
    if H is None: return
    lang = L.Lang([c for c in map(tup, H) if c["arity"] <= 2 and L.PROBE.look(c["body"])])
    dump(prefix, f"oracle_{group}.json", [{"arm": "ORACLE", "n": 80, "concepts": lang.c, "rows": panel(data(prefix, group)["eval"], lang)}])


def law(prefix, group):
    """C-4 as adopted (nsub, C2c): its own stream; at each n the panel is solved from a copy of the state (a forked process)"""
    import contextlib, io
    import l3pc_fast as F
    from nsub import run as R, solve as S
    from nsub.ctx import Config, Context
    K = json.load(open(os.path.join(HERE, "results/L3/phaseB/ar58/calibration.json")))["k_cpu_per_application"]
    F.install(); D = data(prefix, group); ctx = Context(Config(**R.CONFIGS["C2c"]), "wu", K); snaps = {}; d = os.path.join(OUT, f"{prefix}runs"); os.makedirs(d, exist_ok=True)

    class Stop(Exception): pass

    def fns(lib):
        seen = {}
        def go(f):
            if id(f) in seen: return
            seen[id(f)] = f
            for g in f.deps.values(): go(g)
            if f.struct[0] == "R": go(f.sub)
        for f in lib.values(): go(f)
        return list(seen.values())

    def probe(i, o, tab, lib, meta, active):
        F.MEMO.clear()
        if i in NS:
            snaps[i] = {"items": len(lib), "active": len(active), "work": ctx.apps[0]}
            pid = os.fork()
            if pid == 0:
                code = 1
                try:
                    rows, G = [], fns(lib); keep = [(dict(g.pred), g.top) for g in G]
                    for e in D["eval"]:
                        F.MEMO.clear(); P, A, U, st0 = [], [], [], None; t = {e["offset"] + j: v for j, v in enumerate(e["fit"])}
                        for f in FS:
                            ctx.cfg.cpu = 20.0 * f; a0 = ctx.apps[0]; unk = p = None
                            try:
                                st = S.solve(t, lib, active, 0, "ML", ctx.now() + ctx.cfg.cpu, [], ctx, None, []); a = ctx.apps[0] - a0
                                if st is not None: fn = R.build_fn(t, st, lib, ctx); p = [fn(n) for n in e["judged_idx"]]
                            except MemoryError:
                                st, unk, a = None, "memory", ctx.apps[0] - a0
                            ctx.end_task()
                            for g, (q, top) in zip(G, keep): g.pred = dict(q); g.top = top
                            P.append(p); A.append(a); U.append(unk); st0 = S.show(st) if st is not None and f == 1.0 else st0
                        rows.append({"id": e["id"], "s": st0, "p": P, "a": A, "unk": U})
                    json.dump(rows, open(os.path.join(d, f".law_{group}_{i}.json"), "w")); code = 0
                finally:
                    os._exit(code)
            assert os.waitpid(pid, 0)[1] == 0
        if i == max(NS): raise Stop

    rows = []
    with contextlib.redirect_stdout(io.StringIO()):
        try: R.run_stream(D["learn"] + D["learn"][:1], "ML", ctx, None, lambda *a: (rows.append(ctx.apps[0]), probe(*a)))
        except Stop: pass
    out = [{"arm": "LAW", "n": n, **snaps[n], "rows": json.load(open(os.path.join(d, f".law_{group}_{n}.json")))} for n in NS]
    for n in NS: os.remove(os.path.join(d, f".law_{group}_{n}.json"))
    dump(prefix, f"law_{group}.json", out)


if __name__ == "__main__":
    cmd, prefix, group = sys.argv[1], sys.argv[2].replace("-", ""), sys.argv[3]
    resource.setrlimit(resource.RLIMIT_AS, (6 * 2 ** 30,) * 2) if cmd == "law" else None
    if cmd == "all":
        from concurrent.futures import ThreadPoolExecutor
        def job(a):
            c, g = a; f = os.path.join(OUT, f"{prefix}runs/{c}_{g}.json")
            if os.path.exists(f): return
            t = time.time(); subprocess.run([sys.executable, os.path.abspath(__file__), c, prefix or "-", g], check=True, env={**os.environ, "PYTHONHASHSEED": "0"})
            print(time.strftime("%H:%M:%S"), c, g, round(time.time() - t, 1), flush=True)
        G = group.split(",")
        with ThreadPoolExecutor(int(sys.argv[4])) as ex:
            list(ex.map(job, [("learn", g) for g in G]))
            if sys.argv[5:] != ["learn"]: list(ex.map(job, [(c, g) for g in G for c in ("eval", "oracle", "law") if c != "oracle" or g[0] == "W"]))
    else:
        {"learn": learn, "eval": evaluate, "oracle": oracle, "law": law, "long": long}[cmd](prefix, group)
