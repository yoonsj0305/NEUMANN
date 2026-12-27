"""SR9 host: holds task truth (suite references), sends public observations to the unified worker under opaque ids,
answers its observe requests, and writes the results back under family names in the SR8 record format.
Usage: python3 l3w_host.py MODE dom out.json [--set all|dev|consumed] [--library lib.json] [--save-library out_lib.json]"""
import hashlib, json, subprocess, sys, time
import loop2, loop3, loop3_suite as S, splits
import l3s5_axiom as X, l3s7_axiom as S7


def enc(v):
    return [enc(a) for a in v] if isinstance(v, tuple) else v


def dec(v):
    return tuple(dec(a) for a in v) if isinstance(v, list) else v


def opaque(dom, fam, seed):
    return "t" + hashlib.sha256(f"{dom}|{fam}|{seed}|sr9".encode()).hexdigest()[:10]


def rename(spec, back):
    if isinstance(spec, dict):
        out = {k: rename(v, back) for k, v in spec.items()}
        if out.get("form") == "C1":
            out["concept_family"] = back.get(out["concept_family"], out["concept_family"])
        return out
    if isinstance(spec, list):
        return [rename(a, back) for a in spec]
    return spec


WORKER_DIR = None


PRICE = 0.0       # SR17: CPU seconds per oracle query, passed to the worker's budget
QUERY_CAP, TASK_CPU, FIT_N = None, None, None      # EVAL1 interface (None = unlimited / all fit points)
AR3 = None                                          # AR3: worker options ("ar3" in the request), None = not sent


def run_session(mode, dom, seed, fams, library):
    loop3.set_dom(dom)
    ids, back, tasks, refs = {}, {}, [], {}
    for fam in fams:
        tid = opaque(dom, fam, seed); ids[fam] = tid; back[tid] = fam
        ref = S.FAMILIES[dom][fam]; refs[tid] = ref
        task = S.make_task(loop2.DOM, ref, f"{seed}:{fam}")
        fitl = [[enc(x), enc(y)] for p in ("train", "test", "valid") for x, y in task[p]]
        tasks.append({"id": tid, "fit": fitl[:FIT_N] if FIT_N else fitl})
    req = {"kind": "law-session", "public": {"domain": dom, "tasks": tasks, "library": library, "price": PRICE,
                                             "query_cap": QUERY_CAP, "task_cpu": TASK_CPU}}
    if AR3 is not None:
        req["public"]["ar3"] = AR3
    asked = {}
    child = subprocess.Popen([sys.executable, "-B", "l3w_worker.py", mode], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             text=True, cwd=WORKER_DIR)
    child.stdin.write(json.dumps(req) + "\n"); child.stdin.flush()
    n_obs, result = 0, None
    while line := child.stdout.readline():
        msg = json.loads(line)
        if msg[0] == "result":
            result = msg[1]; break
        _, tid, x = msg
        n_obs += 1
        asked[tid] = asked.get(tid, 0) + 1
        try:
            y = refs[tid](dec(x))
        except Exception:
            y = None
        child.stdin.write(json.dumps(enc(y)) + "\n"); child.stdin.flush()
    child.stdin.close(); rc = child.wait()
    import resource
    if result is None:
        return {"records": {}, "library": [], "denied_access": None, "cpu": None, "worker_defect": True,
                "query_cap_violations": None}, back, n_obs, rc
    result["child_maxrss_mb"] = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss // 1024   # largest child so far
    result["asked_per_task"] = asked
    result["query_cap_violations"] = sum(1 for v in asked.values() if QUERY_CAP is not None and v > QUERY_CAP)
    return result, back, n_obs, rc


def main():
    global WORKER_DIR
    mode, dom, out = sys.argv[1:4]
    WORKER_DIR = sys.argv[sys.argv.index("--worker") + 1] if "--worker" in sys.argv else None
    global PRICE, QUERY_CAP, TASK_CPU, FIT_N
    PRICE = float(sys.argv[sys.argv.index("--price") + 1]) if "--price" in sys.argv else 0.0
    QUERY_CAP = int(sys.argv[sys.argv.index("--query-cap") + 1]) if "--query-cap" in sys.argv else None
    TASK_CPU = float(sys.argv[sys.argv.index("--task-cpu") + 1]) if "--task-cpu" in sys.argv else None
    FIT_N = int(sys.argv[sys.argv.index("--fit-n") + 1]) if "--fit-n" in sys.argv else None
    global AR3
    a3 = sys.argv[sys.argv.index("--ar3") + 1] if "--ar3" in sys.argv else None
    AR3 = None if a3 is None else (json.load(open(a3)) if a3.endswith(".json") else json.loads(a3))
    which = sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else "all"
    lib_in = json.load(open(sys.argv[sys.argv.index("--library") + 1])) if "--library" in sys.argv else {}
    splits.guard(S7.PAIRS, S7.HASH, allow_eval=True)
    dev = {tuple(p) for p in S7.MAN["dev"]}
    fams = [f for d, f in S7.PAIRS if d == dom and (which == "all" or ((d, f) in dev) == (which == "dev"))]
    res, libs, meta = {}, {}, {}
    for seed in X.SEEDS:
        t0 = time.time()
        result, back, n_obs, rc = run_session(mode, dom, seed, fams, lib_in.get(seed, []))
        for tid, r in result["records"].items():
            r["spec"] = rename(r["spec"], back)
            res[f"{back[tid]}|{seed}"] = r
        libs[seed] = result["library"]
        meta[seed] = {"observe_answered": n_obs, "rc": rc, "denied_access": result["denied_access"],
                      "worker_cpu": result["cpu"], "wall": round(time.time() - t0, 1),
                      "library_in": len(lib_in.get(seed, [])), "library_out": len(result["library"]),
                      "child_maxrss_mb": result.get("child_maxrss_mb"), "budget": result.get("budget"),
                      "query_cap_violations": result.get("query_cap_violations"), "worker_defect": result.get("worker_defect", False)}
        print(seed, meta[seed], flush=True)
    json.dump({"arm": mode, "dom": dom, "set": which, "results": res, "session": meta}, open(out, "w"), indent=1, default=str)
    if "--save-library" in sys.argv:
        json.dump(libs, open(sys.argv[sys.argv.index("--save-library") + 1], "w"), default=str)


if __name__ == "__main__":
    main()
