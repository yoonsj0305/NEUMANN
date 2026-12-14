"""AR8: paired comparison of arms in one run directory (174 tasks: public 4 + E1 E2 R1 R2).
Usage: python3 l3ar8_cmp.py <dir> <ref arm> <arm> [<arm> ...]
Prints per arm: V/W/U counts, queries (by phase), worker CPU, process CPU, verdict changes vs the reference arm."""
import json, os, sys
from collections import Counter

SETS = ("eval1", "probe", "attention", "memory", "E1", "E2", "R1", "R2")


def load(d, arm):
    out = {}
    for s in SETS:
        p = f"{d}/{s}_{arm}.json"
        if os.path.exists(p):
            for r in json.load(open(p)):
                out[(s, r["name"])] = r
    return out


def summary(R):
    c = Counter(r["verdict"] for r in R.values())
    ph = Counter()
    for r in R.values():
        for k, v in (r.get("queries_by_phase") or {}).items():
            ph[k] += v
    return {"n": len(R), "V": c["VERIFIED"], "W": c["WRONG"], "U": c["UNSOLVED"] + c["UNKNOWN"],
            "queries": sum(r["queries"] for r in R.values()), "by_phase": dict(ph),
            "queries_pubE": sum(r["queries"] for (s, _), r in R.items() if s not in ("R1", "R2")),
            "worker_cpu": round(sum(r.get("worker_task_cpu") or 0 for r in R.values()), 1),
            "process_cpu": round(sum(r["process_cpu"] for r in R.values()), 1),
            "max_process_cpu": max(r["process_cpu"] for r in R.values()),
            "max_rss_mb": max((r.get("rusage") or {}).get("maxrss_mb") or 0 for r in R.values()),
            "defects": c["DEFECT"]}


def main(d, ref, *arms):
    Rf = load(d, ref)
    out = {ref: summary(Rf)}
    for a in arms:
        Ra = load(d, a)
        s = summary(Ra)
        s["changes_vs_ref"] = [[k[0], k[1], Rf[k]["verdict"], Ra[k]["verdict"], (Rf[k].get("spec") or {}).get("form"),
                                (Ra[k].get("spec") or {}).get("form")] for k in sorted(Ra) if k in Rf and Rf[k]["verdict"] != Ra[k]["verdict"]]
        s["cpu_ratio_vs_ref"] = round(s["process_cpu"] / out[ref]["process_cpu"], 3)
        out[a] = s
    return out


if __name__ == "__main__":
    print(json.dumps(main(*sys.argv[1:]), indent=1))
