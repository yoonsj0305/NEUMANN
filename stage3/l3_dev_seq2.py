"""Remaining dev runs after the dev2 L/F pair. Scope reduced at 2026-12-10 ~01:50 KST: rule 7 reached (a 4th change
would be needed), so the frozen change-3 configuration is completed, not altered. Order: positive control (D3), from-
scratch attempts dev3/dev4 (M2), composition probe (M3). L runs for dev3/dev4 dropped (M5 dev signal measured on dev2)."""
import json, os, subprocess, time
OUT = "results/L3/dev"
TIMEOUT = {"list": "1200", "rel": "1800"}
def run(dom, fam, seed, tag, lib):
    base = f"{OUT}/{tag}_{dom}_{fam}_{seed}"
    if os.path.exists(base + ".json"):
        return
    json.dump(lib, open(base + ".lib.json", "w"))
    subprocess.run(["python3", "loop3_supervise.py", base + ".sup.json", "timeout", TIMEOUT.get(dom, "3600"), "python3",
                    "l3_dev.py", dom, fam, seed, base + ".json", base + ".lib.json"],
                   stdout=open(base + ".log", "w"), stderr=subprocess.STDOUT)
while subprocess.run(["pgrep", "-f", "l3_dev.py list collapse_runs dev2"], capture_output=True).returncode == 0:
    time.sleep(15)
lib = json.load(open(f"{OUT}/library_A.json"))
for dom, fam, seed in (("rel", "equivalence_closure", "dev2"), ("rel", "common_descendant", "dev1")):
    run(dom, fam, seed, "PC", [])
for seed in ("dev3", "dev4"):
    for dom, fam in (("nat", "collatz_step"), ("nat", "popcount"), ("list", "collapse_runs")):
        run(dom, fam, seed, "F", [])
run("list", "collapse_runs", "dev2", "L", lib)
print("done", flush=True)
