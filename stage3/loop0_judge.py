"""LOOP-0 verdict against results/LOOP0/LOOP0_PREREG.md. usage: python loop0_judge.py out.json"""
import json, sys, statistics
W = [f"w{k}" for k in range(1, 6)]
L = lambda c, w: json.load(open(f"results/LOOP0/{c}_{w}.json"))
rows, crit_eq = {}, []
pool = {c: 0 for c in ("F30k", "F300k", "F3M", "L", "R", "LP")}
cpu = {c: 0.0 for c in pool}
deep, false_acc = 0, []
for w in W:
    r = {c: L(c, w) for c in pool}
    for c, d in r.items():
        pool[c] += len(d["solved"]); cpu[c] += d["cpu"]
        false_acc += [f"{c}:{w}:{i}" for i, v in d["solved"].items() if not v["final_exact"]]
    if any(v["level"] >= 5 for v in r["L"]["solved"].values()):
        deep += 1
    target = len(r["F3M"]["solved"]); acc = 0.0; reach = None
    for h in r["L"]["hist"]:
        acc += h["cpu"]
        if h["total_solved"] >= target:
            reach = acc; break
    ratio = (reach / r["F3M"]["cpu"]) if reach is not None else None
    crit_eq.append(ratio)
    rows[w] = {c: {"solved": len(d["solved"]), "by_level": d["by_level"], "cpu": d["cpu"]} for c, d in r.items()}
    rows[w]["L_cpu_to_reach_F3M"] = reach; rows[w]["ratio"] = ratio
ok_ratio = [x for x in crit_eq if x is not None and x <= 0.1]
crit = {"1_L_more_than_F3M_at_less_cpu": pool["L"] > pool["F3M"] and cpu["L"] <= cpu["F3M"],
        "2_L_more_than_R": pool["L"] > pool["R"],
        "3_level5_in_3_of_5_worlds": deep >= 3,
        "4_10x_at_equal_capability": len(ok_ratio) >= 4 and statistics.median([x if x is not None else 1e9 for x in crit_eq]) <= 0.1,
        "5_no_false_accept": not false_acc}
out = {"criteria": crit, "answer": "예" if all(crit.values()) else "아니오", "pooled_solved": pool,
       "pooled_cpu": {k: round(v, 1) for k, v in cpu.items()}, "ratio_L_to_F3M_at_equal_capability": crit_eq,
       "worlds_with_level5": deep, "false_accepts": false_acc, "per_world": rows}
json.dump(out, open(sys.argv[1], "w"), indent=1)
print(json.dumps({k: out[k] for k in ("criteria", "answer", "pooled_solved", "pooled_cpu", "ratio_L_to_F3M_at_equal_capability", "worlds_with_level5", "false_accepts")}, indent=1))
