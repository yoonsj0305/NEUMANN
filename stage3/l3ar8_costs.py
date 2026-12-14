"""AR8 (diagnosis): residual cost map of I8 from py-spy raw stacks (results/L3/ar8/prof, runs results/L3/ar8/profile_runs).
Attribution by function names on the stack (no line numbers): the stage (setup / exact / search / verify / revise) and,
inside search, the family. Samples are scaled to each task's measured process CPU. Also splits every stage by whether the
family that spent it is the family of the task's answer. Usage: python3 l3ar8_costs.py [<prof dir> <runs dir> <arm> <out json>]"""
import json, os
from collections import Counter, defaultdict
import l3ar6_costs as A

import sys
PROF, RUNS, ARM, OUT = (sys.argv[1:5] if len(sys.argv) > 4 else
                        ("results/L3/ar8/prof", "results/L3/ar8/profile_runs", "I8", "results/L3/ar8/costs_I8.json"))


def family(names):
    if "fit_c2_goal" in names:
        return "C2"
    if "fit_K" in names or "invent_constants" in names:
        return "K"
    if "axiomatize" in names:
        return "L1"
    if "fit_rec" in names or "fit_L3" in names:
        return "L3/L4r"
    if "fit_direct" in names or "guarded" in names:
        return "L4x"
    if "classify" in names:
        return "classify"
    return None


def stage(names):
    if "revise" in names:
        return "revise"
    if "solve" not in names:
        return "setup" if "session_ar2" in names or "invent_constants" in names else "import/other"
    if "exact_candidates" in names:
        return "exact"
    if "search_candidates" in names:
        return "search"
    return "verify"


FORM = {"K2": "K", "K4": "K", "C2": "C2", "L1": "L1", "L3": "L3/L4r", "L4r": "L3/L4r", "L4x": "L4x"}


def main():
    st, fam, fam_ans, n, total = Counter(), Counter(), Counter(), 0, 0.0
    for s in A.SETS:
        p = f"{RUNS}/{s}_{ARM}.json"
        if not os.path.exists(p):
            continue
        for r in json.load(open(p)):
            f = f"{PROF}/{A.tid_of(r['name'])}.txt"
            if not os.path.exists(f):
                continue
            n += 1
            rows = [l.rsplit(" ", 1) for l in open(f) if l.strip()]
            S = sum(int(c) for _, c in rows) or 1
            cpu = r["process_cpu"]; total += cpu
            ans = FORM.get((r.get("spec") or {}).get("form"))
            for stack, c in rows:
                names = [x for x, _, _ in A.frames(stack)]
                w = cpu * int(c) / S
                g = stage(names); st[g] += w
                fm = family(names)
                if g == "search" and fm:
                    fam[fm] += w
                    fam_ans[(fm, "answer" if fm == ans else "not answer")] += w
    T = total
    out = {"tasks": n, "total_cpu": round(T, 1),
           "stages": {k: [round(v, 1), round(100 * v / T, 1)] for k, v in st.most_common()},
           "search_by_family": {k: [round(v, 1), round(100 * v / T, 1)] for k, v in fam.most_common()},
           "search_family_by_answer": {f"{a}|{b}": round(v, 1) for (a, b), v in fam_ans.most_common()},
           "amdahl_if_removed": {k: round(1 / (1 - v / T), 2) for k, v in st.items() if v < T}}
    json.dump(out, open(OUT, "w"), indent=1)
    return out


if __name__ == "__main__":
    print(json.dumps(main(), indent=1))
