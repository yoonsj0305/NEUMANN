"""AR8 D (diagnostic, step 1): where the C2, K and L1 family CPU of I5 goes, by whether the family's law is the task's
answer. Reuses the AR6 py-spy raw stacks of I5 (results/L3/ar6/prof, runs results/L3/ar6/profile_runs, arm SS6 = I5
options on the frozen ar5b). A family's work on a task whose answer comes from another family (or no answer) is the
cost of establishing that this family does not explain the task better: the part a constructive method must make cheap.
Usage: python3 l3ar8_diag.py"""
import json, os
from collections import Counter, defaultdict
import l3ar6_costs as A

FAM_OF_FORM = {"K2": "K", "K4": "K", "C2": "C2", "L1": "L1"}


def family_of(stack):
    names = [f for f, _, _ in A.frames(stack)]
    if "fit_c2_goal" in names:
        return "C2"
    if "fit_K" in names or "invent_constants" in names:
        return "K"
    if "axiomatize" in names:
        return "L1"
    return None


def main():
    use, waste, ntask = defaultdict(float), defaultdict(float), Counter()
    by_outcome = defaultdict(Counter)
    total = 0.0
    for s in A.SETS:
        p = f"{A.RUNS}/{s}_SS6.json"
        for r in json.load(open(p)):
            f = f"{A.PROF}/{A.tid_of(r['name'])}.txt"
            if not os.path.exists(f):
                continue
            rows = [l.rsplit(" ", 1) for l in open(f) if l.strip()]
            S = sum(int(c) for _, c in rows) or 1
            cpu = r["process_cpu"]; total += cpu
            form = (r.get("spec") or {}).get("form")
            ans = FAM_OF_FORM.get(form)
            per = Counter()
            for st, c in rows:
                fam = family_of(st)
                if fam:
                    per[fam] += cpu * int(c) / S
            for fam, v in per.items():
                (use if ans == fam else waste)[fam] += v
                ntask[fam] += 1
                by_outcome[fam][(r["verdict"], form if ans == fam else "other/none")] += v
    out = {"total_cpu": round(total, 1), "families": {}}
    for fam in ("C2", "K", "L1"):
        u, w = use[fam], waste[fam]
        out["families"][fam] = {"cpu": round(u + w, 1), "share_of_total": round(100 * (u + w) / total, 1),
                                "cpu_on_tasks_it_answers": round(u, 1), "cpu_elsewhere": round(w, 1),
                                "tasks_touched": ntask[fam],
                                "by_outcome": {f"{a}|{b}": round(v, 1) for (a, b), v in by_outcome[fam].most_common()}}
    return out


if __name__ == "__main__":
    o = main()
    os.makedirs("results/L3/ar8", exist_ok=True)
    json.dump(o, open("results/L3/ar8/diag_families.json", "w"), indent=1)
    print(json.dumps(o, indent=1))
