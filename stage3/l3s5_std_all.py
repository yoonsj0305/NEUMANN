"""SR5 comparator: human-schema standard S on every dev attempt (same caps as SR1: 900 s wall, 2 GiB)."""
import os, subprocess
import l3s5_axiom as X
OUT = "results/L3/sr5/S"
os.makedirs(OUT, exist_ok=True)
for dom in ("nat", "list", "rel"):
    for fam in X.dev_families(dom):
        for seed in X.SEEDS:
            b = f"{OUT}/S_{dom}_{fam}_{seed}"
            if os.path.exists(b + ".sup.json"):
                continue
            subprocess.run(["python3", "loop3_supervise.py", b + ".sup.json", "timeout", "900", "python3", "l3s1_std.py",
                            dom, fam, seed, b + ".json"], stdout=open(b + ".log", "w"), stderr=subprocess.STDOUT)
print("done", flush=True)
