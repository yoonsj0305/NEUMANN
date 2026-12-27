"""Phase B baseline of the frozen AR58 engine (contract results/L3/PHASEB_CONTRACT.md). The engine files are not
modified; this process only wraps engine functions from outside.

  calibrate                 k = pure CPU per operation application (fixed work: first 12 REL tasks, base leaf bank, max_ops=4)
  run <arm> <mode> <rep>    mode cpu: AR58 as frozen (CPU-time budget), coarse wrappers only
                            mode wu:  the engine modules' clock is replaced by (operation applications x k): a deterministic
                                      work-unit budget with the same nominal size; real CPU is measured separately
Output: results/L3/phaseB/ar58/<arm>_<mode>_<rep>.json (frozen rows + per-task cost decomposition)"""
import json, os, sys, time, types, hashlib, resource, collections
import loop2, loop3
import l3p1 as P, l3f55

OUT = "results/L3/phaseB/ar58"
REAL = time.process_time
APPS = [0]


def wrap_ops():
    for D in (loop2.UNARY, loop2.BINARY):
        for k, f in list(D.items()):
            if getattr(f, "_pb", False):
                continue
            def g(*a, _f=f):
                APPS[0] += 1
                return _f(*a)
            g._pb = True
            D[k] = g


def install_counting():
    orig = loop3.set_dom
    def set_dom(d):
        r = orig(d); wrap_ops(); return r
    loop3.set_dom = set_dom
    P.loop3.set_dom = set_dom


def calibrate():
    st = json.load(open("results/L3/ar58/streams.json"))["REL"][:12]
    loop3.set_dom("nat")
    banks = []
    for o in st:
        tab = {o["offset"] + j: o["terms"][j] for j in range(16)}
        xs = [n for n in sorted(tab) if n - 3 in tab]
        base = {"x": tuple(xs), "r1": tuple(tab[n - 1] for n in xs), "r2": tuple(tab[n - 2] for n in xs), "r3": tuple(tab[n - 3] for n in xs)}
        banks.append((base, (-1,) * len(xs)))                      # unreachable target: full bank to max_ops
    t0 = REAL()
    for b, y in banks:
        l3f55.enum_first(b, y, float("inf"), max_ops=4)
    pure = REAL() - t0
    wrap_ops(); APPS[0] = 0
    for b, y in banks:
        l3f55.enum_first(b, y, float("inf"), max_ops=4)
    k = pure / APPS[0]
    json.dump({"pure_cpu": pure, "applications": APPS[0], "k_cpu_per_application": k}, open(f"{OUT}/calibration.json", "w"), indent=1)
    print("k", k, "apps", APPS[0], "pure", pure)


def run(arm, mode, rep):
    stream = "REL"
    acc = collections.defaultdict(float)
    banks = collections.Counter(); bank_cpu = collections.Counter()
    task = {}
    per_task = []
    if mode == "wu":
        k = json.load(open(f"{OUT}/calibration.json"))["k_cpu_per_application"]
        clock = types.SimpleNamespace(**{a: getattr(time, a) for a in dir(time) if not a.startswith("__")})
        clock.process_time = lambda: APPS[0] * k
        P.time = clock; l3f55.time = clock
        install_counting()
    oe, od, os_, oc = l3f55.enum_first, P.direct, P.solve, P.Fn.__call__

    def enum_w(leaves, ys, t_end, *a, **kw):
        key = hashlib.md5(repr(sorted(leaves.items())).encode()).hexdigest()
        t0, a0 = REAL(), APPS[0]
        r = oe(leaves, ys, t_end, *a, **kw)
        dt = REAL() - t0
        banks[key] += 1; bank_cpu[key] += dt
        task["enum_cpu"] = task.get("enum_cpu", 0) + dt; task["enum_apps"] = task.get("enum_apps", 0) + APPS[0] - a0
        task["enum_calls"] = task.get("enum_calls", 0) + 1
        return r

    def direct_w(*a, **kw):
        r = od(*a, **kw)
        if r is not None and "t0" in task and task.get("first") is None:
            task["first"] = REAL() - task["t0"]
        return r

    def solve_w(tab, lib, cids, depth, arm_, t_end, formed):
        if depth == 0:
            task.clear(); task["t0"] = REAL(); task["a0"] = APPS[0]; task["first"] = None
        r = os_(tab, lib, cids, depth, arm_, t_end, formed)
        if depth == 0:
            task["solve_cpu"] = REAL() - task["t0"]; task["solve_apps"] = APPS[0] - task["a0"]; task["found"] = r is not None
            task["t_after"] = REAL()
        return r

    depth_in_call = [0]
    def call_w(self, n):
        if depth_in_call[0]:
            return oc(self, n)
        fr = sys._getframe(1)
        while fr is not None and fr.f_code.co_name.startswith("<"):
            fr = fr.f_back
        caller = fr.f_code.co_name if fr is not None else "?"
        depth_in_call[0] = 1; t0 = REAL()
        try:
            return oc(self, n)
        finally:
            depth_in_call[0] = 0
            cat = "knowledge_exec" if caller in ("direct", "direct_w", "solve", "solve_w", "solve_top") else "run_phase_exec"
            acc[cat + "_cpu"] += REAL() - t0; acc[cat + "_calls"] += 1

    l3f55.enum_first = enum_w; P.enum_first = enum_w; P.direct = direct_w; P.solve = solve_w; P.Fn.__call__ = call_w
    data_out = f"/tmp/pb_ar58_{arm}_{mode}_{rep}"
    # per-task bookkeeping: wrap the row append through run's rows by reading the result afterwards
    orig_build = P.build_fn
    def build_w(*a, **kw):
        t0 = REAL(); r = orig_build(*a, **kw); acc["build_cpu"] += REAL() - t0; return r
    P.build_fn = build_w
    tasks_cost = []
    orig_solve_w = P.solve
    def solve_top(tab, lib, cids, depth, arm_, t_end, formed):
        r = orig_solve_w(tab, lib, cids, depth, arm_, t_end, formed)
        if depth == 0:
            tasks_cost.append({k: (round(v, 4) if isinstance(v, float) else v) for k, v in task.items() if k not in ("t0", "a0", "t_after")})
        return r
    P.solve = solve_top
    t_all = REAL()
    P.run(stream, arm, data_out)
    total = REAL() - t_all
    rows = json.load(open(f"{data_out}/{stream}_{arm}.json"))["rows"]
    tot_enum = sum(bank_cpu.values())
    rebuild = sum(bank_cpu[h] * (banks[h] - 1) / banks[h] for h in banks if banks[h] > 1)
    solved = [c for c in tasks_cost if c.get("found")]
    out = {"arm": arm, "mode": mode, "rep": rep, "hashseed": os.environ.get("PYTHONHASHSEED"),
           "rows": [{"id": r["id"], "verdict": r["verdict"], "struct": r["struct"], "cpu_engine_clock": r["cpu"]} for r in rows],
           "task_cost": tasks_cost,
           "totals": {"process_cpu": round(total, 2), "enum_cpu": round(tot_enum, 2), "enum_calls": sum(banks.values()),
                      "distinct_leaf_banks": len(banks), "rebuild_cpu": round(rebuild, 2),
                      "applications": APPS[0] if mode == "wu" else None,
                      "found_cpu": round(sum(c["solve_cpu"] for c in solved), 2),
                      "found_cpu_until_first": round(sum(c["first"] for c in solved if c.get("first") is not None), 2),
                      **{k: round(v, 3) for k, v in acc.items()},
                      "maxrss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)}}
    os.makedirs(OUT, exist_ok=True)
    json.dump(out, open(f"{OUT}/{arm}_{mode}_{rep}.json", "w"), indent=1)
    print(json.dumps(out["totals"]))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    if sys.argv[1] == "calibrate":
        calibrate()
    else:
        run(sys.argv[2], sys.argv[3], sys.argv[4])
