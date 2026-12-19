"""DET verdict against DET_PREREG.md. usage: python det_judge.py out.json"""
import sys, json, glob


def load(tag):
    return json.load(open(glob.glob(f"results/CHAIN/chain_admit1_order11_n*_top7_contract1_{tag}.json")[0]))


def peak(tag):
    for line in open(f"results/CHAIN/LOG_{tag}.stdout.log"):
        if line.startswith("PEAK_RSS_MB"):
            v = line.split(); return {"peak_rss_mb": float(v[1]), "proc_cpu_s": float(v[5])}
    return {}


def verdicts(r):
    out = {"strict": set(), "REFUTED": [], "UNVERIFIED_RESOURCE": []}
    for n, s in r["solved"].items():
        j = s.get("judge") or {}
        if "memory" in j:
            out["UNVERIFIED_RESOURCE"].append(n)
        elif j and min(j.values()) == 1.0:
            out["strict"].add(n)
        else:
            out["REFUTED"].append(n)
    return out


runs = {}
for k in range(1, 6):
    t = f"DT_acc_{k}"
    r = load(t); V = verdicts(r)
    runs[t] = {"strict": sorted(V["strict"]), "n_strict": len(V["strict"]), "REFUTED": V["REFUTED"],
               "UNVERIFIED_RESOURCE": V["UNVERIFIED_RESOURCE"], "attempts": r.get("attempts_total"),
               "virtual_s": round(r["wclock"]["virtual_s"], 3), "real_cpu_s": r["wclock"]["real_cpu_s"],
               "per_task": {n: [n in r["solved"], s.get("attempts")] for n, s in sorted(r["disc_status"].items())},
               "counts": r["wclock"]["counts"], **peak(t)}
ref = runs["DT_acc_1"]
for t in runs:
    runs[t]["watchdog"] = load(t)["wclock"].get("watchdog", [])
same = all(v["watchdog"] == ref["watchdog"] for v in runs.values()) and all(v["strict"] == ref["strict"] and v["attempts"] == ref["attempts"] and v["virtual_s"] == ref["virtual_s"]
           and v["per_task"] == ref["per_task"] for v in runs.values())
dq = verdicts(load("DQ_acc"))["strict"]
contracts = json.load(open("results/CHAIN/contracts_det.json"))
crit = {"1_identical_5_runs": same,
        "2_keeps_DQ_158": dq <= set(ref["strict"]),
        "3_no_refuted": all(not v["REFUTED"] for v in runs.values()),
        "4_memory_2GiB": all(v.get("peak_rss_mb", 0) <= 2147 for v in runs.values()),
        "5_contracts": all(c["holds"] for c in contracts) and len(contracts) == 28}
cpu = [v["proc_cpu_s"] for v in runs.values()]
out = {"criteria": crit, "answer": "예" if all(crit.values()) else "아니오",
       "n_strict": [v["n_strict"] for v in runs.values()], "attempts": [v["attempts"] for v in runs.values()],
       "virtual_s": [v["virtual_s"] for v in runs.values()], "real_cpu_s": cpu,
       "real_cpu_mean": round(sum(cpu) / len(cpu), 1), "lost_vs_DQ": sorted(dq - set(ref["strict"])),
       "gained_vs_DQ": sorted(set(ref["strict"]) - dq), "unverified": {t: v["UNVERIFIED_RESOURCE"] for t, v in runs.items()},
       "peak_rss_mb": [v.get("peak_rss_mb") for v in runs.values()], "watchdog": [v["watchdog"] for v in runs.values()], "counts_run1": ref["counts"]}
json.dump(out, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1, ensure_ascii=False))
