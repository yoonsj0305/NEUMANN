"""L3-SR0 dev sequence (development only; the 12 failure families are seen data).
Phase A (acquisition, each with an empty library; first attempt with a growing library is kept in dev_first_attempt/): collatz_step dev1 -> popcount dev1 -> collapse_runs dev1.
Phase B (M5 dev signal): every family x dev2..dev4, with the phase-A library (L) and with it emptied (F, forgetting).
Positive control (M1/D3): rel equivalence_closure dev2, common_descendant dev1 (fix is not in the grammar).
Each attempt is a separate supervised process (CPU, RSS). Library = JSON list of [combinator, nP, nQ]."""
import json, os, subprocess, sys
OUT = "results/L3/dev"
os.makedirs(OUT, exist_ok=True)
TIMEOUT = {"list": "1200"}        # dev change of scope (not of method): collapse attempts capped at 1,200 s wall


def run(dom, fam, seed, tag, lib):
    base = f"{OUT}/{tag}_{dom}_{fam}_{seed}"
    if os.path.exists(base + ".json"):
        return json.load(open(base + ".json"))
    libf = base + ".lib.json"
    json.dump(lib, open(libf, "w"))
    subprocess.run(["python3", "loop3_supervise.py", base + ".sup.json", "timeout", TIMEOUT.get(dom, "3600"), "python3", "l3_dev.py",
                    dom, fam, seed, base + ".json", libf], stdout=open(base + ".log", "w"), stderr=subprocess.STDOUT)
    return json.load(open(base + ".json")) if os.path.exists(base + ".json") else {"status": "no output"}
import time
while not os.path.exists(f"{OUT}/A_list_collapse_runs_dev1.json") and subprocess.run(["pgrep", "-f", "l3_dev.py list collapse_runs dev1"], capture_output=True).returncode == 0:
    time.sleep(20)
lib = []
for dom, fam in (("nat", "collatz_step"), ("nat", "popcount"), ("list", "collapse_runs")):
    r = run(dom, fam, "dev1", "A", [])           # acquisitions are independent (library tokens are measured in B)
    if r.get("acquired"):
        import ast
        comb, nP, nQ = ast.literal_eval(r["acquired"])
        lib = lib + [[repr(comb), nP, nQ]]
json.dump(lib, open(f"{OUT}/library_A.json", "w"))
for seed in ("dev2", "dev3", "dev4"):
    for dom, fam in (("nat", "collatz_step"), ("nat", "popcount")):
        run(dom, fam, seed, "L", lib)
        run(dom, fam, seed, "F", [])
    run("list", "collapse_runs", seed, "F", [])
run("list", "collapse_runs", "dev2", "L", lib)    # M3 probe: can the acquired combinators compose?
for dom, fam, seed in (("rel", "equivalence_closure", "dev2"), ("rel", "common_descendant", "dev1")):
    run(dom, fam, seed, "PC", [])
print("done", flush=True)
