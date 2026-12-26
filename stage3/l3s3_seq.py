"""SR3 driver (contract L3_SR3_CONTRACT.md, c9878d66). Groups Hier / Flat / F / R, all = SR2 AFM setting except the
memory. Tasks: redundant_edges_removed dev1-4 and the other five closure families on dev2. Two workers, order
shuffled with a fixed seed."""
import json, os, random, subprocess, threading, time
from concurrent.futures import ThreadPoolExecutor
OUT = "results/L3/sr3"
LIBS = {"Hier": f"{OUT}/library_hier.json", "Flat": f"{OUT}/library_flat.json", "F": None, "R": f"{OUT}/library_rand.json"}
TASKS = [("redundant_edges_removed", s) for s in ("dev1", "dev2", "dev3", "dev4")] + \
        [(f, "dev2") for f in ("transitive_closure", "equivalence_closure", "strong_component_equivalence",
                                "mutual_reachability", "common_descendant")]
lock = threading.Lock()


def run(g, fam, seed):
    d = f"{OUT}/{g}"; os.makedirs(d, exist_ok=True)
    base = f"{d}/{g}_{fam}_{seed}"
    if os.path.exists(base + ".sup.json"):
        return
    lib = LIBS[g]
    if lib is None:
        lib = base + ".lib.json"; json.dump([], open(lib, "w"))
    subprocess.run(["python3", "loop3_supervise.py", base + ".sup.json", "timeout", "900", "python3", "l3s1_dev.py",
                    "AFM", "rel", fam, seed, base + ".json", lib], stdout=open(base + ".log", "w"), stderr=subprocess.STDOUT)
    with lock:
        print(time.strftime("%H:%M:%S"), g, fam, seed, "done", flush=True)


if __name__ == "__main__":
    jobs = [(g, f, s) for f, s in TASKS for g in LIBS]
    random.Random(20261210).shuffle(jobs)
    with ThreadPoolExecutor(2) as ex:
        list(ex.map(lambda j: run(*j), jobs))
    print("all done", flush=True)
