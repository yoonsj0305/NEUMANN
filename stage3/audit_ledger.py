"""Re-audit of reported task CPU (C14) and of the 0.99 judge threshold (C28) from raw logs and results.
usage: python audit_ledger.py out.json"""
import sys, json, glob, re
from collections import defaultdict
out = {"ledger": {}, "strict_judge": {}}
call = re.compile(r"^\s+(?:unsolved \((-?[0-9.]+)s\)|SOLVED round \d+ cpu (-?[0-9.]+)s)")
start = re.compile(r"^\[(.+?) round \d+\] (\S+) \(library")
for tag in ["LL_acc"] + [f"LL_reset_{k}" for k in (1, 2, 3, 4)] + ["FA_A_new", "FA_B_old", "FA_B_new"]:
    js = glob.glob(f"results/CHAIN/chain_admit1_order11_n*_top7_contract1_{tag}.json")
    if not js:
        continue
    r = json.load(open(js[0]))
    life, cur = defaultdict(float), None
    for line in open(f"results/CHAIN/LOG_{tag}.stdout.log"):
        m = start.match(line)
        if m:
            cur = m.group(2); continue
        m = call.match(line)
        if m and cur:
            v = float(m.group(1) or m.group(2))
            if v > 0:
                life[cur] += v
    rep = sum(r["task_cpu"].values())
    tot = sum(life.values())
    under = {n: round(life[n] - r["task_cpu"].get(n, 0), 2) for n in life if life[n] - r["task_cpu"].get(n, 0) > 0.5}
    out["ledger"][tag] = {"reported_task_cpu": round(rep, 2), "sum_of_solve_calls": round(tot, 2),
                          "tasks_under_reported": len(under), "under_by": round(sum(under.values()), 2)}
for f in sorted(glob.glob("results/CHAIN/chain_admit1_order11_n*_top7_contract1_*.json")):
    r = json.load(open(f))
    sol = r.get("solved", {})
    loose = [n for n, s in sol.items() if isinstance(s.get("judge"), dict) and s["judge"] and 0.99 <= min(s["judge"].values()) < 1.0]
    if loose:
        out["strict_judge"][f.split("contract1_")[1][:-5]] = loose
json.dump(out, open(sys.argv[1], "w"), indent=1)
print(json.dumps(out["ledger"], indent=1)); print("solved at >=0.99 but <1.0:", out["strict_judge"])
