"""budget curves and pre-registered criteria for LEAN2 (independent tasks)"""
import json, sys, re
B = [0.1, 0.3, 1, 3, 10, 30, 60]
def load(tag, log):
    d = json.load(open(f"results/CHAIN/chain_admit1_order11_n24_top7_contract1_{tag}.json"))
    peak = proc = None
    for line in open(log):
        m = re.search(r"PEAK_RSS_MB ([\d.]+) WALL_S ([\d.]+) PROC_CPU_S ([\d.]+)", line)
        if m: peak, proc = float(m.group(1)), float(m.group(3))
    return d, peak, proc
rows = {}
for tag, log in [("IND_L2", "/tmp/indL2.log"), ("IND_A2", "/tmp/indA2.log"), ("IND_E", "/tmp/indE.log")]:
    try:
        d, peak, proc = load(tag, log)
    except FileNotFoundError:
        continue
    tc = d["task_cpu"]; sol = d["solved"]
    ok = {n for n, v in sol.items() if min(v["judge"].values()) >= 0.99}
    curve = [sum(1 for n in ok if sol[n]["cpu_loop"] <= b) for b in B]
    rows[tag] = dict(solved=len(sol), ok=len(ok), task_cpu=d["task_cpu_sum"], curve=curve, peak=peak, proc=proc,
                     cpu_total=d["cpu_total"], solved_mean=round(sum(sol[n]["cpu_loop"] for n in sol) / max(1, len(sol)), 4),
                     unsolved=d["unsolved"])
for t, r in rows.items():
    print(t, json.dumps(r))
if "IND_L2" in rows and "IND_A2" in rows:
    L, A = rows["IND_L2"], rows["IND_A2"]
    print("ratio task cpu A2/L2", round(A["task_cpu"] / L["task_cpu"], 2), "proc cpu ratio", round(A["proc"] / L["proc"], 2))
