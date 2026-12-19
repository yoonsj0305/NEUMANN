"""SR1 dev driver (contract results/L3/L3_SR1_DEV_CONTRACT.md). Two workers. Arms B0, A, B, S on the 14 dev tasks
(order shuffled per task with a fixed seed to spread CPU contention); after B0's dev1 attempts finish, the library L
(B0's accepted dev1 combinators) and the random library R are built and arm C runs with L and with R on the 9
dev2-4 nat/list tasks (C with F == B0). Every attempt: timeout 900 s wall, RLIMIT_AS 2 GiB, external supervisor."""
import json, os, random, subprocess, threading, time
from concurrent.futures import ThreadPoolExecutor
OUT = "results/L3/sr1"
FAMS = [("nat", "collatz_step"), ("nat", "popcount"), ("list", "collapse_runs")]
TASKS = [(d, f, s) for s in ("dev1", "dev2", "dev3", "dev4") for d, f in FAMS] + \
        [("rel", "equivalence_closure", "dev2"), ("rel", "common_descendant", "dev1")]
WALL = "900"
lock = threading.Lock()


def run(arm, dom, fam, seed, lib=None, tag=None):
    tag = tag or arm
    d = f"{OUT}/{tag}"
    os.makedirs(d, exist_ok=True)
    base = f"{d}/{tag}_{dom}_{fam}_{seed}"
    if os.path.exists(base + ".json") or os.path.exists(base + ".sup.json"):
        return
    if arm == "S":
        cmd = ["python3", "l3s1_std.py", dom, fam, seed, base + ".json"]
    else:
        cmd = ["python3", "l3s1_dev.py", arm, dom, fam, seed, base + ".json"] + ([lib] if lib else [])
    subprocess.run(["python3", "loop3_supervise.py", base + ".sup.json", "timeout", WALL] + cmd,
                   stdout=open(base + ".log", "w"), stderr=subprocess.STDOUT)
    with lock:
        print(time.strftime("%H:%M:%S"), tag, dom, fam, seed, "done", flush=True)


def build_libraries():
    lib = []
    for dom, fam in FAMS:
        f = f"{OUT}/B0/B0_{dom}_{fam}_dev1.json"
        if os.path.exists(f):
            r = json.load(open(f))
            if r.get("acquired"):
                import ast
                comb, nP, nQ = ast.literal_eval(r["acquired"])
                lib.append([repr(comb), nP, nQ])
    json.dump(lib, open(f"{OUT}/library_L.json", "w"))
    subprocess.run(["python3", "l3s1_rand.py", f"{OUT}/library_L.json", f"{OUT}/library_R.json"],
                   stdout=open(f"{OUT}/library_R.log", "w"), stderr=subprocess.STDOUT)
    return lib


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    rng = random.Random(20261210)
    jobs = []
    for t in TASKS:
        arms = ["B0", "A", "B", "S"]
        rng.shuffle(arms)
        jobs += [(a,) + t for a in arms]
    # B0 dev1 first so that the library exists for C as early as possible
    jobs.sort(key=lambda j: 0 if (j[0] == "B0" and j[3] == "dev1") else 1)
    with ThreadPoolExecutor(2) as ex:
        list(ex.map(lambda j: run(*j), jobs[:3]))           # the three B0 dev1 attempts
        build_libraries()
        cj = [("C", d, f, s, f"{OUT}/library_L.json", "C_L") for d, f, s in TASKS if s != "dev1" and d != "rel"] + \
             [("C", d, f, s, f"{OUT}/library_R.json", "C_R") for d, f, s in TASKS if s != "dev1" and d != "rel"]
        rest = jobs[3:] + cj
        rng.shuffle(rest)
        list(ex.map(lambda j: run(*j), rest))
    print("all done", flush=True)
