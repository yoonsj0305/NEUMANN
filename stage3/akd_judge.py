"""AKD-0 verdict against AKD_PREREG.md (strict judge: solved = every judged example exact, == 1.0).
usage: python akd_judge.py out.json [prefix]   (prefix AK by default; dev runs use akdv with one stream)"""
import sys, json, glob
PRE = sys.argv[2] if len(sys.argv) > 2 else "AK"
STREAMS = ["s1", "s2", "ext"] if PRE == "AK" else [""]


def load(tag):
    return json.load(open(glob.glob(f"results/CHAIN/chain_admit1_order11_n*_top7_contract1_{tag}.json")[0]))


def peak(tag):
    for f in (f"results/CHAIN/LOG_{tag}.stdout.log", f"/tmp/{tag}.log"):
        try:
            for line in open(f):
                if line.startswith("PEAK_RSS_MB"):
                    v = line.split(); return {"peak_rss_mb": float(v[1]), "proc_cpu_s": float(v[5])}
        except FileNotFoundError:
            pass


def strict(r):
    return {n for n, s in r["solved"].items() if s["judge"] and min(s["judge"].values()) == 1.0}


def fa(r):
    return sorted(n for n, s in r["solved"].items() if not s["judge"] or min(s["judge"].values()) < 1.0)


def tag(mode, s):
    return f"{PRE}_{mode}_{s}" if s else f"{PRE}_{mode}"


rows, pool = {}, {"diag": {}, "ctrl": {}, "orac": {}}
for s in STREAMS:
    R = {m: load(tag(m, s)) for m in ("diag", "ctrl", "orac")}
    for m, r in R.items():
        ss = strict(r)
        exp_tasks = {n: t for ph in r["akd"] for n, t in ph["tasks"].items()}
        cpu = sum(e["cpu"] for t in exp_tasks.values() for e in t.get("experiments", []))
        by_exp = {n for n, t in exp_tasks.items() if any(e["solved"] for e in t.get("experiments", []))}
        pool[m][s] = {"entered": len(exp_tasks), "solved_by_experiments": sorted(by_exp & ss),
                      "experiment_cpu": round(cpu, 1), "false_accepts": fa(r), **(peak(tag(m, s)) or {})}
    D = {n: t for ph in R["diag"]["akd"] for n, t in ph["tasks"].items()}
    orac_solved = strict(R["orac"])
    ctrl_solved = strict(R["ctrl"])
    for n, t in D.items():
        if t.get("solved_before_experiments"):
            continue
        rows[(s, n)] = {"diagnosis": t.get("diagnosis"), "hypotheses": len(t.get("hypotheses", [])),
                        "experiments": len(t.get("experiments", [])), "stop_cause": t.get("stop_cause"),
                        "oracle_solved": n in orac_solved, "control_solved": n in ctrl_solved,
                        "diag_solved": n in strict(R["diag"])}
unreach = [v for v in rows.values() if v["diagnosis"] in ("repr", "data")]
prec = sum(not v["oracle_solved"] for v in unreach) / len(unreach) if unreach else None
repaired = {k: v for k, v in rows.items() if v["diagnosis"] in ("repr:repaired by vocab", "transfer:from experiments") and v["diag_solved"]}
causal_rep = {k: v for k, v in repaired.items() if not v["oracle_solved"] and not v["control_solved"]}
dom = lambda n: n.split("_")[0]
tot = lambda m, f: sum(pool[m][s][f] if not isinstance(pool[m][s][f], list) else len(pool[m][s][f]) for s in STREAMS)
contracts = json.load(open("results/CHAIN/contracts_akd.json"))
crit = {"1_hypotheses_and_experiments": all(v["hypotheses"] >= 2 and v["experiments"] >= 1 for v in rows.values()),
        "3_unreachable_precision_0.8": prec is not None and len(unreach) >= 5 and prec >= 0.8,
        "4_repair_causal_3_in_2_domains": len(causal_rep) >= 3 and len({dom(k[1]) for k in causal_rep}) >= 2,
        "5_efficiency_vs_control": tot("diag", "solved_by_experiments") >= tot("ctrl", "solved_by_experiments")
                                   and tot("diag", "experiment_cpu") <= tot("ctrl", "experiment_cpu"),
        "7_no_false_accept": all(not pool[m][s]["false_accepts"] for m in pool for s in STREAMS),
        "7_memory_2GiB": all(pool[m][s].get("peak_rss_mb", 0) <= 2147 for m in pool for s in STREAMS),
        "7_contracts": all(c["holds"] for c in contracts)}
if PRE == "AK":
    old, new = load("DL_acc"), load("DQ_acc")
    crit["6_base_keeps_157"] = strict(old) <= strict(new)
    crit["7_no_false_accept"] &= not fa(new)
    pres = {"DL_acc": len(strict(old)), "DQ_acc": len(strict(new)), "lost": sorted(strict(old) - strict(new)),
            "gained": sorted(strict(new) - strict(old)), **(peak("DQ_acc") or {}), "attempts": new.get("attempts_total")}
else:
    pres = None
from collections import Counter
out = {"criteria": crit, "answer": "예" if all(crit.values()) else "아니오",
       "diagnoses": dict(Counter(v["diagnosis"] for v in rows.values())),
       "unreachable_claims": len(unreach), "unreachable_precision": prec,
       "repaired_by_vocab": {f"{k[0]}:{k[1]}": v for k, v in repaired.items()},
       "repaired_causal": sorted(f"{k[0]}:{k[1]}" for k in causal_rep),
       "pool": pool, "preservation": pres,
       "per_task": {f"{k[0]}:{k[1]}": v for k, v in rows.items()}}
json.dump(out, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: out[k] for k in ("criteria", "answer", "diagnoses", "unreachable_claims", "unreachable_precision",
                                       "repaired_causal", "preservation")}, indent=1, ensure_ascii=False))
for m in pool:
    print(m, {s: {k: (len(v) if isinstance(v, list) else v) for k, v in pool[m][s].items()} for s in STREAMS})
