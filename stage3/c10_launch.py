"""Integrity launcher for the frozen AR10 candidate C10 (DECISIONS 2026-12-14 22:34); a copy of i5_launch.py with C10 pins. Lives outside the deployment, which
is not modified.

Usage (an evaluator runs this instead of `python3 l3w_worker.py <mode>`):
    python3 c10_launch.py <deploy_dir> <mode> [--opts C10_OPTS.json] [--log run_identity.jsonl]

At start it recomputes the deployment tree hash from the .py files (the l3w_build rule) and compares it with the pinned
C10 hash, checks the mode (LQYFU or LQYU) and the option file hash. Every law-session request is forwarded to the worker
with public.ar3 = the pinned C10 options; a request that already carries different options is refused. The identity
(deployment hash, mode, options hash, time) is written to the log and added to every result as "run_identity".
Any mismatch prints one ["integrity-error", reason] line and exits with status 3 before the worker sees the request.
Protocol otherwise unchanged: line JSON, the evaluator answers ["observe", ...] lines as with the bare worker."""
import hashlib, json, os, subprocess, sys, time

I5_DEPLOY_SHA = "04deeec75e5d9b5a86424859fc16b03bb88e197a1ea8f3db1f0df58afa11ec49"   # name kept from i5_launch.py: the C10 deployment (ar10a)
I5_OPTS = {"reuse": True, "streams": True, "reserve": 4, "ss": True, "pool": 8, "lazy_k": True, "ss_revise": True, "goal": True, "probe": 4, "semantic": True, "low_first": True, "evidence_all": True, "evidence_k": True, "const_semantic": True, "consts_snapshot": True, "gate_all": True, "chain_virtual": True, "virtual_rank": True, "guard_lazy": True, "k_screen": True, "lc": True}   # C10 options
MODES = ("LQYFU", "LQYU")


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"))


def opts_sha(o):
    return hashlib.sha256(canon(o).encode()).hexdigest()


def tree_sha(d):
    files = {fn: hashlib.sha256(open(os.path.join(d, fn), "rb").read()).hexdigest()
             for fn in sorted(os.listdir(d)) if fn.endswith(".py")}
    return hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()


def fail(reason):
    print(json.dumps(["integrity-error", reason]), flush=True)
    sys.exit(3)


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        fail("usage: i5_launch.py <deploy_dir> <mode> [--opts file] [--log file]")
    deploy, mode = a[0], a[1]
    opts = json.load(open(a[a.index("--opts") + 1])) if "--opts" in a else I5_OPTS
    log = a[a.index("--log") + 1] if "--log" in a else None
    sha = tree_sha(deploy)
    if sha != I5_DEPLOY_SHA:
        fail(f"deployment hash {sha} != pinned I5 {I5_DEPLOY_SHA}")
    if mode not in MODES:
        fail(f"mode {mode} is not an I5 mode {MODES}")
    if opts_sha(opts) != opts_sha(I5_OPTS):
        fail(f"options hash {opts_sha(opts)} != pinned I5 options {opts_sha(I5_OPTS)}")
    ident = {"deployment_sha256": sha, "mode": mode, "options_sha256": opts_sha(opts), "options": opts,
             "launched_unix": round(time.time(), 3)}
    if log:
        with open(log, "a") as f:
            f.write(json.dumps(ident) + "\n")
    worker = subprocess.Popen([sys.executable, "-B", "l3w_worker.py", mode], cwd=deploy, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, text=True, bufsize=1)
    for line in sys.stdin:
        msg = json.loads(line)
        if isinstance(msg, dict) and msg.get("kind") == "law-session":
            pub = msg.setdefault("public", {})
            if "ar3" in pub and canon(pub["ar3"]) != canon(opts):
                worker.kill()
                fail("request carries options different from the pinned C10 options")
            pub["ar3"] = dict(opts)
        worker.stdin.write(json.dumps(msg) + "\n"); worker.stdin.flush()
        while True:                                   # relay worker lines until it needs the evaluator again
            out = worker.stdout.readline()
            if not out:
                worker.wait()
                sys.exit(worker.returncode)
            m = json.loads(out)
            if isinstance(m, list) and m and m[0] == "result":
                m[1]["run_identity"] = ident
                print(json.dumps(m), flush=True)
                break
            print(out.rstrip("\n"), flush=True)
            if isinstance(m, list) and m and m[0] == "observe":
                break
    worker.stdin.close()
    worker.wait()
    sys.exit(worker.returncode)


if __name__ == "__main__":
    main()
