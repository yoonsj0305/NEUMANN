"""SR2 driver (contract results/L3/L3_SR2_CONTRACT.md, aea11dcb). Curriculum over 6 relational closure families
(order: fixed shuffle, seed 20261210). Groups: L (AF + memory, accumulating), R (AF + random memory mirroring L's
library at each step), F (AF, no memory), N (no AF; SR1-int setting, own accumulating memory), S (human schemas).
Two workers: [L then R] and [F, N, S]."""
import ast, json, os, random, subprocess, threading, time
OUT = "results/L3/sr2"
FAMS = ["transitive_closure", "equivalence_closure", "mutual_reachability", "strong_component_equivalence",
        "common_descendant", "redundant_edges_removed"]
random.Random(20261210).shuffle(FAMS)
SEED = "dev1"
lock = threading.Lock()


def log(*a):
    with lock:
        print(time.strftime("%H:%M:%S"), *a, flush=True)


def run(tag, arm, fam, lib):
    d = f"{OUT}/{tag}"
    os.makedirs(d, exist_ok=True)
    base = f"{d}/{tag}_{fam}"
    if not os.path.exists(base + ".sup.json"):
        if arm == "S":
            cmd = ["python3", "l3s1_std.py", "rel", fam, SEED, base + ".json"]
        else:
            libf = base + ".lib.json"
            json.dump(lib, open(libf, "w"))
            cmd = ["python3", "l3s1_dev.py", arm, "rel", fam, SEED, base + ".json", libf]
        subprocess.run(["python3", "loop3_supervise.py", base + ".sup.json", "timeout", "900"] + cmd,
                       stdout=open(base + ".log", "w"), stderr=subprocess.STDOUT)
    log(tag, fam, "done")
    try:
        return json.load(open(base + ".json"))
    except Exception:
        return {}


def sequence(tag, arm, libs_out=None, mirror=None):
    lib = []
    for k, fam in enumerate(FAMS):
        if mirror is not None:          # R: random combinators with the signatures of L's library at this step
            lib = []
            for i, (c, nP, nQ) in enumerate(mirror[k]):
                import l3s1_rand as RD
                p = RD.sample_like(ast.literal_eval(c), nP, nQ, seed=20261210 + 100 * k + i)
                if p is not None:
                    lib.append([repr(p), nP, nQ])
        if libs_out is not None:
            libs_out.append(list(lib))
        r = run(tag, arm, fam, lib)
        if mirror is None and r.get("acquired"):
            comb, nP, nQ = ast.literal_eval(r["acquired"])
            entry = [repr(comb), nP, nQ]
            if entry not in lib:
                lib = lib + [entry]
    json.dump(lib, open(f"{OUT}/library_{tag}_final.json", "w"))


def worker_a():
    libs = []
    sequence("L", "AFM", libs_out=libs)
    json.dump(libs, open(f"{OUT}/library_L_steps.json", "w"))
    sequence("R", "AFM", mirror=libs)


def worker_b():
    for fam in FAMS:
        run("F", "AFM", fam, [])
    sequence("N", "N")
    for fam in FAMS:
        run("S", "S", fam, None)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    json.dump(FAMS, open(f"{OUT}/curriculum.json", "w"))
    log("curriculum", FAMS)
    ta, tb = threading.Thread(target=worker_a), threading.Thread(target=worker_b)
    ta.start(); tb.start(); ta.join(); tb.join()
    log("all done")
