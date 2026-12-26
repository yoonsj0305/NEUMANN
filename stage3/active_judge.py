"""ACTIVE verdict against ACTIVE_PREREG.md (strict judge: solved = every judged example exact, == 1.0).
usage: python active_judge.py out.json"""
import sys, json, glob
POL = ["direct", "random", "human", "autonomous", "random_sweep"]
SEEDS = [1, 2]


def load(tag):
    return json.load(open(glob.glob(f"results/CHAIN/chain_admit1_order11_n*_top7_contract1_{tag}.json")[0]))


def proc(tag):
    for line in open(f"results/CHAIN/LOG_{tag}.stdout.log"):
        if line.startswith("PEAK_RSS_MB"):
            v = line.split(); return {"peak_rss_mb": float(v[1]), "proc_cpu_s": float(v[5])}


def strict(r):
    return {n for n, s in r["solved"].items() if s["judge"] and min(s["judge"].values()) == 1.0}


def false_acc(r):
    return sorted(n for n, s in r["solved"].items() if not s["judge"] or min(s["judge"].values()) < 1.0)


def auc(r):
    """anytime: per phase (1/B) * integral of the solved count over the phase's CPU, summed over phases"""
    tot = 0.0
    for s in r["schedule"]:
        t = n = a = 0.0
        for st in s["steps"]:
            a += n * st[2]; t += st[2]; n += bool(st[3])
        tot += (a + n * max(0.0, s["budget"] - t)) / s["budget"]
    return tot


runs, table = {}, {}
for p in POL:
    for k in SEEDS:
        tag = f"AC_{p}_s{k}"
        r = load(tag)
        ss = strict(r)
        per = {ph: sum(n in ss for n in names) for ph, names in r["phases"]}
        spent = sum(s["spent"] for s in r["schedule"])
        steps = [st for s in r["schedule"] for st in s["steps"]]
        # a solve inside a sweep: a small slice that solved, given after another problem was admitted
        small = sum(1 for st in steps if st[3] and abs(st[1] - 2.0) < 1e-6)
        runs[tag] = {"solved": len(ss), "auc": round(auc(r), 3), "per_phase": per, "spent": round(spent, 1), "false_accepts": false_acc(r),
                     "solved_by_small_slice": small, **proc(tag)}
for p in POL:
    table[p] = {"solved": sum(runs[f"AC_{p}_s{k}"]["solved"] for k in SEEDS),
                "spent": round(sum(runs[f"AC_{p}_s{k}"]["spent"] for k in SEEDS), 1),
                "auc": round(sum(runs[f"AC_{p}_s{k}"]["auc"] for k in SEEDS), 3)}
    table[p]["solved_per_100cpu"] = round(100 * table[p]["solved"] / table[p]["spent"], 2)
budget_ok = True
for k in SEEDS:
    sp = [runs[f"AC_{p}_s{k}"]["spent"] for p in POL]
    m = sum(sp) / len(sp)
    budget_ok &= all(abs(x - m) <= 0.05 * m for x in sp)
better = lambda x, y: (table[x]["solved"], table[x]["auc"]) > (table[y]["solved"], table[y]["auc"])
old, new = load("DL_acc"), load("DP_acc")
so, sn = strict(old), strict(new)
contracts = json.load(open("results/CHAIN/contracts_active.json"))
fa = {t: v["false_accepts"] for t, v in runs.items() if v["false_accepts"]}
fa_dp = false_acc(new)
crit = {"1_contracts_hold": all(c["holds"] for c in contracts),
        "2_default_engine_no_loss": so <= sn,
        "3_no_false_accept_strict": not fa and not fa_dp,
        "4_memory_2GiB": all(v["peak_rss_mb"] <= 2147 for v in runs.values()) and proc("DP_acc")["peak_rss_mb"] <= 2147,
        "5_equal_budget_5pct": budget_ok,
        "6_autonomous_gt_direct": better("autonomous", "direct"),
        "7_autonomous_gt_random": better("autonomous", "random")}
out = {"criteria": crit, "answer": "예" if all(crit.values()) else "아니오", "pooled": table, "runs": runs,
       "report_autonomous_vs_human": table["autonomous"]["solved"] - table["human"]["solved"],
       "report_autonomous_vs_random_sweep": table["autonomous"]["solved"] - table["random_sweep"]["solved"],
       "default_engine": {"DL_acc_strict": len(so), "DP_acc_strict": len(sn), "lost": sorted(so - sn),
                          "gained": sorted(sn - so), "false_accepts": fa_dp,
                          "attempts_DL": old.get("attempts_total"), "attempts_DP": new.get("attempts_total"),
                          "process_DL": proc("DL_acc"), "process_DP": proc("DP_acc")}}
json.dump(out, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1, ensure_ascii=False))
