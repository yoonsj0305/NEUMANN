"""Phase C-0: record the frozen AR58 engine (l3p1 @ 9a32e9dd) in the common comparison format, without modifying it.
Everything is wrapped from outside in this process only.

Common comparison format (one JSON per run; written by this file for the frozen engine and by nsub/run.py for the new
substrate, and compared by l3pc_cmp.py):
  tasks[i] = {id, struct (canonical show()), predictions {n: value|None} (what the engine computed for the judged
              indices, in the order it computed them), verdict_inproc (frozen engine only; the new engine has none),
              apps (operation applications during solve; wu mode), cpu (real process CPU of solve),
              calls [[tag, depth, leaves_md5, target_md5, max_ops, need, result, apps_delta]] (every enumeration call)}
  totals = {process_cpu, applications, maxrss_mb, per_tag {tag: [calls, apps, cpu]}}
mode cpu: frozen CPU-time budget. mode wu: the engine modules' clock = applications x k (Phase B calibration).
Usage: python3 l3pc_old.py <stream> <arm> <mode> <outfile>"""
import hashlib, json, os, resource, sys, time, types, collections
import loop2, loop3
import l3p1 as P, l3f55

REAL = time.process_time
APPS = [0]
K = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results/L3/phaseB/ar58/calibration.json")))["k_cpu_per_application"]


def md5(x):
    return hashlib.md5(repr(x).encode()).hexdigest()[:16]


def wrap_ops():
    for D in (loop2.UNARY, loop2.BINARY):
        for k, f in list(D.items()):
            if getattr(f, "_pc", False):
                continue
            def g(*a, _f=f):
                APPS[0] += 1
                return _f(*a)
            g._pc = True
            D[k] = g


def main(stream, arm, mode, outfile):
    if mode == "wu":
        clock = types.SimpleNamespace(**{a: getattr(time, a) for a in dir(time) if not a.startswith("__")})
        clock.process_time = lambda: APPS[0] * K
        P.time = clock; l3f55.time = clock
        orig_sd = loop3.set_dom
        def set_dom(d):
            r = orig_sd(d); wrap_ops(); return r
        loop3.set_dom = set_dom; P.loop3.set_dom = set_dom
    tasks, cur = [], {}
    depth = [0]
    per_tag = collections.defaultdict(lambda: [0, 0, 0.0])
    oe, os_, oc = l3f55.enum_first, P.solve, P.Fn.__call__

    def enum_w(leaves, ys, t_end, max_ops=None, need=()):
        tag = "tiny" if (need and max_ops == 2) else ("concept" if need else "main")
        a0, c0 = APPS[0], REAL()
        r = oe(leaves, ys, t_end, max_ops=max_ops, need=need)
        da, dc = APPS[0] - a0, REAL() - c0
        cur.setdefault("calls", []).append([tag, depth[0], md5(list(leaves.items())), md5(ys), max_ops, list(need), repr(r), da])
        per_tag[tag][0] += 1; per_tag[tag][1] += da; per_tag[tag][2] += dc
        return r

    def solve_w(tab, lib, cids, d, arm_, t_end, formed):
        if d == 0:
            cur.clear(); cur["a0"] = APPS[0]; cur["c0"] = REAL(); cur["predictions"] = []
        depth[0] = d
        r = os_(tab, lib, cids, d, arm_, t_end, formed)
        depth[0] = d
        if d == 0:
            cur["apps"] = APPS[0] - cur.pop("a0"); cur["cpu"] = round(REAL() - cur.pop("c0"), 4)
            tasks.append(cur.copy())
        return r

    def call_w(self, n):
        fr = sys._getframe(1)
        while fr is not None and fr.f_code.co_name.startswith("<"):
            fr = fr.f_back
        v = oc(self, n)
        if fr is not None and fr.f_code.co_name == "run" and tasks:
            tasks[-1]["predictions"].append([n, v])
        return v

    l3f55.enum_first = enum_w; P.enum_first = enum_w; P.solve = solve_w; P.Fn.__call__ = call_w
    t_all = REAL()
    tmp = f"/tmp/pc_old_{stream}_{arm}_{mode}_{os.getpid()}"
    P.run(stream, arm, tmp)
    total = REAL() - t_all
    rows = json.load(open(f"{tmp}/{stream}_{arm}.json"))["rows"]
    assert len(rows) == len(tasks)
    out = []
    for r, t in zip(rows, tasks):
        out.append({"id": r["id"], "struct": r["struct"], "verdict_inproc": r["verdict"], "predictions": t["predictions"],
                    "apps": t["apps"], "cpu": t["cpu"], "calls": t.get("calls", [])})
    json.dump({"engine": "frozen AR58 l3p1@9a32e9dd", "stream": stream, "arm": arm, "mode": mode, "k": K, "tasks": out,
               "totals": {"process_cpu": round(total, 2), "applications": APPS[0] if mode == "wu" else None,
                          "maxrss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
                          "per_tag": {k: [v[0], v[1], round(v[2], 2)] for k, v in per_tag.items()}}},
              open(outfile, "w"))
    print(stream, arm, mode, "solved_inproc", sum(r["verdict"] == "VERIFIED" for r in rows), "cpu", round(total, 1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
