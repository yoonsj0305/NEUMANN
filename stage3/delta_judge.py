"""DELTA verdict against DELTA_PREREG.md (strict judge: solved = every judged example exact, == 1.0).
usage: python sound_judge.py out.json"""
import sys, json, glob, re
from collections import defaultdict
EXPECTED_LOSS = set()


def load(tag):
    return json.load(open(glob.glob(f"results/CHAIN/chain_admit1_order11_n*_top7_contract1_{tag}.json")[0]))


def proc(tag):
    for line in open(f"results/CHAIN/LOG_{tag}.stdout.log"):
        if line.startswith("PEAK_RSS_MB"):
            v = line.split(); return {"peak_rss_mb": float(v[1]), "proc_cpu_s": float(v[5])}


def strict(r):
    return {n for n, s in r["solved"].items() if s["judge"] and min(s["judge"].values()) == 1.0}


def calls(tag):
    call = re.compile(r"^\s+(?:unsolved \((-?[0-9.]+)s\)|SOLVED round \d+ cpu (-?[0-9.]+)s)")
    start = re.compile(r"^\[(.+?) round \d+\] (\S+) \(library")
    L, cur = defaultdict(float), None
    for line in open(f"results/CHAIN/LOG_{tag}.stdout.log"):
        m = start.match(line)
        if m:
            cur = m.group(2); continue
        m = call.match(line)
        if m and cur and float(m.group(1) or m.group(2)) > 0:
            L[cur] += float(m.group(1) or m.group(2))
    return L


old, new = load("SD_acc"), load("DL_acc")
so, sn = strict(old), strict(new)
fa = sorted(n for n, s in new["solved"].items() if not s["judge"] or min(s["judge"].values()) < 1.0)
contracts = json.load(open("results/CHAIN/contracts_delta.json"))
life = sum(new["task_cpu"].values()); logged = sum(calls("DL_acc").values())
p_old, p_new = proc("SD_acc"), proc("DL_acc")
lost = sorted(so - sn)
crit = {"1_contracts_hold": all(c["holds"] for c in contracts),
        "2_no_unexplained_loss": set(lost) <= EXPECTED_LOSS,
        "3_no_false_accept_strict": not fa,
        "4_ledger_complete": life >= 0.99 * logged,
        "5_memory_2GiB": p_new["peak_rss_mb"] <= 2147,
        "6_fewer_attempts": sum(st.get("attempts", 0) for st in new["disc_status"].values()) < sum(st.get("attempts", 0) for st in old["disc_status"].values()),
        "7_cpu_not_more": p_new["proc_cpu_s"] <= p_old["proc_cpu_s"]}
out = {"criteria": crit, "answer": "예" if all(crit.values()) else "아니오", "solved_old_strict": len(so),
       "solved_new_strict": len(sn), "lost": lost, "gained": sorted(sn - so), "false_accepts": fa,
       "task_cpu_lifetime_new": round(life, 2), "solve_calls_logged_new": round(logged, 2),
       "task_cpu_old_reported": round(sum(old["task_cpu"].values()), 2), "solve_calls_logged_old": round(sum(calls("SD_acc").values()), 2),
       "process_old": p_old, "process_new": p_new,
       "attempts_old": sum(st.get("attempts", 0) for st in old["disc_status"].values()),
       "attempts_new": sum(st.get("attempts", 0) for st in new["disc_status"].values()),
       "deletang_new": sorted(n for n in sn if n.startswith("del_")),
       "evidence_levels": {k: sum(1 for st in new["disc_status"].values() if st.get("evidence_level", "").startswith(k[:30]))
                           for k in ("OBSERVED: training rows + held-out longer inputs", "OBSERVED: training rows only")}}
json.dump(out, open(sys.argv[1], "w"), indent=1)
print(json.dumps(out, indent=1))
