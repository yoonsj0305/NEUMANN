"""Compare two runs over the same tasks: solved sets (OOD >= 0.99), lost/gained tasks, CPU, memory, false accepts.
usage: python compare_runs.py OLD_TAG NEW_TAG [out.json]"""
import sys
import json
import glob


def load(tag):
    return json.load(open(glob.glob(f"results/CHAIN/chain_admit1_order11_n*_top7_contract1_{tag}.json")[0]))


def proc(tag):
    for path in (f"results/CHAIN/LOG_{tag}.stdout.log", f"/tmp/{tag}.log"):
        try:
            for line in open(path):
                if line.startswith("PEAK_RSS_MB"):
                    v = line.split()
                    return {"peak_rss_mb": float(v[1]), "proc_cpu_s": float(v[5])}
        except FileNotFoundError:
            continue
    return None


def solved(r):
    return {n for n, s in r["solved"].items() if min(s["judge"].values()) >= 0.99}


def fa(r):
    return sorted(n for n, s in r["solved"].items() if min(s["judge"].values()) < 0.99)


def compare(old, new):
    ro, rn = load(old), load(new)
    so, sn = solved(ro), solved(rn)
    names = [n for _, ns in rn["phases"] for n in ns]
    out = {"old": old, "new": new, "tasks": len(names), "solved_old": len(so), "solved_new": len(sn),
           "lost": sorted(so - sn), "gained": sorted(sn - so), "false_accept_old": fa(ro), "false_accept_new": fa(rn),
           "task_cpu_old": round(sum(ro["task_cpu"].values()), 2), "task_cpu_new": round(sum(rn["task_cpu"].values()), 2),
           "process_old": proc(old), "process_new": proc(new),
           "deletang_new": sorted(n for n in sn if n.startswith("del_")),
           "learned_stops": sum("learned stop" in (st.get("cause") or "") for st in rn["disc_status"].values()),
           "struct_skips": sum(str(st.get("struct", "")).startswith("skipped") for st in rn["disc_status"].values())}
    if out["process_old"] and out["process_new"]:
        out["process_ratio"] = round(out["process_old"]["proc_cpu_s"] / out["process_new"]["proc_cpu_s"], 2)
    out["task_ratio"] = round(out["task_cpu_old"] / max(1e-9, out["task_cpu_new"]), 2)
    return out


if __name__ == "__main__":
    o = compare(sys.argv[1], sys.argv[2])
    print(json.dumps(o, indent=1))
    if len(sys.argv) > 3:
        json.dump(o, open(sys.argv[3], "w"), indent=1)
