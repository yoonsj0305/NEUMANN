"""LIFELONG verdict against LIFELONG_PREREG.md. usage: python lifelong_judge.py out.json"""
import sys
import json
import glob


def load(tag):
    f = glob.glob(f"results/CHAIN/chain_admit1_order11_n*_top7_contract1_{tag}.json")
    return json.load(open(f[0])) if f else None


def proc(tag):
    try:
        for line in open(f"results/CHAIN/LOG_{tag}.stdout.log"):
            if line.startswith("PEAK_RSS_MB"):
                v = line.split()
                return {"peak_rss_mb": float(v[1]), "proc_cpu_s": float(v[5])}
    except FileNotFoundError:
        return None


def ok(s):
    return min(s["judge"].values()) >= 0.99


def phase_stats(r, specs):
    out = {"tasks": 0, "solved": 0, "false_accept": [], "task_cpu": 0.0, "holdout_rejects": 0}
    for spec, names in r["phases"]:
        if spec not in specs:
            continue
        for n in names:
            out["tasks"] += 1
            out["task_cpu"] += r["task_cpu"].get(n, 0.0)
            out["holdout_rejects"] += r["disc_status"].get(n, {}).get("holdout_rejects", 0)
            if n in r["solved"]:
                if ok(r["solved"][n]):
                    out["solved"] += 1
                else:
                    out["false_accept"].append(n)
    out["task_cpu"] = round(out["task_cpu"], 2)
    out["cpu_per_solved"] = round(out["task_cpu"] / max(1, out["solved"]), 3)
    return out


acc = load("LL_acc")
rounds = {}
specs_all = [s for s, _ in acc["phases"]]
for k in range(1, 5):
    rounds[k] = {"acc": phase_stats(acc, [s for s in specs_all if s.endswith(f":{k}")])}
    rr = load(f"LL_reset_{k}")
    rounds[k]["reset"] = phase_stats(rr, [s for s, _ in rr["phases"]]) if rr else None
ext_acc = {d: phase_stats(acc, [d]) for d in ("del", "rasp")}
fr = load("LL_fresh_ext")
ext_fresh = {d: phase_stats(fr, [d]) for d in ("del", "rasp")} if fr else None

crit = {}
a1, a4 = rounds[1]["acc"], rounds[4]["acc"]
crit["1_speed_growth"] = a4["task_cpu"] <= 0.5 * a1["task_cpu"] and a4["solved"] >= a1["solved"] - 2
acc24 = sum(rounds[k]["acc"]["task_cpu"] for k in (2, 3, 4))
res24 = sum(rounds[k]["reset"]["task_cpu"] for k in (2, 3, 4))
crit["2_accumulation_cause"] = (acc24 <= 0.5 * res24 and
                                sum(rounds[k]["acc"]["solved"] for k in (2, 3, 4)) >= sum(rounds[k]["reset"]["solved"] for k in (2, 3, 4)))
crit["3_deletang_10"] = ext_acc["del"]["solved"] >= 10
crit["4_external_gain"] = (ext_acc["del"]["solved"] + ext_acc["rasp"]["solved"]) >= (ext_fresh["del"]["solved"] + ext_fresh["rasp"]["solved"]) + 3
fas = [("acc", n) for v in list(rounds.values()) for n in v["acc"]["false_accept"]]
fas += [(f"reset{k}", n) for k, v in rounds.items() if v["reset"] for n in v["reset"]["false_accept"]]
fas += [("acc", n) for d in ext_acc.values() for n in d["false_accept"]]
fas += [("fresh", n) for d in ext_fresh.values() for n in d["false_accept"]]
crit["5_no_false_accept"] = not fas
procs = {t: proc(t) for t in ["LL_acc", "LL_fresh_ext"] + [f"LL_reset_{k}" for k in range(1, 5)]}
crit["6_memory_2GiB"] = all(p and p["peak_rss_mb"] <= 2147 for p in procs.values())
out = {"criteria": crit, "answer": "예" if all(crit.values()) else "아니오", "rounds": rounds, "external_acc": ext_acc,
       "external_fresh": ext_fresh, "false_accepts": fas, "process": procs,
       "acc_rounds2to4_cpu": round(acc24, 2), "reset_rounds2to4_cpu": round(res24, 2)}
json.dump(out, open(sys.argv[1], "w"), indent=1)
print(json.dumps({"criteria": crit, "answer": out["answer"], "false_accepts": fas}, indent=1))
for k, v in rounds.items():
    print(k, "acc", {x: v["acc"][x] for x in ("solved", "tasks", "task_cpu", "cpu_per_solved")},
          "reset", None if not v["reset"] else {x: v["reset"][x] for x in ("solved", "task_cpu", "cpu_per_solved")})
print("ext acc", {d: (v["solved"], v["task_cpu"]) for d, v in ext_acc.items()}, "fresh", {d: (v["solved"], v["task_cpu"]) for d, v in ext_fresh.items()})
print(procs)
