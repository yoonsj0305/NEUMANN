"""AR6 A: residual cost decomposition of I5 from py-spy raw stacks (results/L3/ar6/prof/<tid>.txt).
Each sample is assigned to one stage by the frames on its stack (call sites = line numbers of the frozen I5 copy of
l3ar4_ss.py / l3s5_axiom.py). Usage: python3 l3ar6_costs.py"""
import hashlib, json, os, re
from collections import Counter, defaultdict

PROF, RUNS = "results/L3/ar6/prof", "results/L3/ar6/profile_runs"
SETS = ("eval1", "probe", "attention", "memory", "E1", "E2", "R1", "R2")


def tid_of(name):
    return "t" + str(int(hashlib.sha256(f"AR1|{name}".encode()).hexdigest(), 16) % 10 ** 12)


def frames(stack):
    out = []
    for fr in stack.split(";"):
        m = re.match(r"(.*) \(([^:]+):(\d+)\)", fr.strip())
        if m:
            out.append((m.group(1), os.path.basename(m.group(2)), int(m.group(3))))
        else:
            out.append((fr.strip(), "", 0))
    return out


def solve_site(fs):
    for f, file, line in fs:
        if f == "solve" and file == "l3ar4_ss.py":
            if line == 163:
                return "exact:init"
            if line == 166:
                return "search:init"
            if line == 172:
                return "predict:init"
            if 189 <= line <= 201:
                return "verify:proof-compare"
            if 205 <= line <= 221:
                return "verify:probe"
            if line in (248, 254):
                return "search:research"
            if line in (259, 261, 267):
                return "rediscover"
            return "verify:other"
    return None


def stage(stack):
    fs = frames(stack)
    names = [f for f, _, _ in fs]
    if "revise" in names and any(file == "l3ar4_ss.py" for _, file, _ in fs if _ != ""):
        top = "revise"
    else:
        top = solve_site(fs)
    if top is None:
        if "invent_constants" in names:
            return "setup:constants", None
        if "make_unit_ar2" in names or "unit" in names:
            return "unit", None
        if "<module>" in names and "solve" not in names and "session_ar2" not in names:
            return "setup:import", None
        return "other", None
    # sub-stage
    sub = None
    if "_enum_goal" in names:
        lines = [l for f, file, l in fs if f == "_enum_goal"]
        sub = "enum:last-level" if any(170 <= l <= 180 for l in lines) else "enum:lower-levels"
    elif "enum_terms" in names or "_enum_compose" in names:
        sub = "enum:full"
    if "fit_c2_goal" in names:
        sub = "C2:" + ("least_model" if "_least_model" in names else (sub or "other"))
    elif "axiomatize" in names:
        sub = "L1:" + ("discover" if "discover" in names and "determines" not in names else
                       "determines" if "determines" in names else "minimize" if "minimize" in names else "other")
    elif "fit_K" in names:
        sub = "K:" + (sub or "other")
    elif "fit_rec" in names:
        sub = "L3/L4r:" + (sub or "other")
    elif "fit_direct" in names or "guarded" in names:
        sub = "L4x:" + (sub or "other")
    elif "classify" in names:
        sub = "classify"
    elif "exact_candidates" in names:
        sub = "exact:" + (sub or ("concept-predict" if "predictor" in " ".join(names) else "other"))
    elif "_least_model" in names or "_greatest_model" in names:
        sub = "models(predict)"
    return top, sub


def main():
    per_set, per_dom, sub_by_top, tot = defaultdict(Counter), defaultdict(Counter), defaultdict(Counter), Counter()
    task_cpu, n = Counter(), 0
    for s in SETS:
        p = f"{RUNS}/{s}_SS6.json"
        if not os.path.exists(p):
            continue
        for r in json.load(open(p)):
            f = f"{PROF}/{tid_of(r['name'])}.txt"
            if not os.path.exists(f):
                continue
            n += 1
            rows = [l.rsplit(" ", 1) for l in open(f) if l.strip()]
            S = sum(int(c) for _, c in rows) or 1
            cpu = r["process_cpu"]
            task_cpu[s] += cpu
            for st, c in rows:
                top, sub = stage(st)
                w = cpu * int(c) / S                                 # samples scaled to the measured process CPU
                per_set[s][top] += w; per_dom[r["domain"]][top] += w; tot[top] += w
                if sub:
                    sub_by_top[top][sub] += w
    T = sum(tot.values())
    out = {"tasks_profiled": n, "total_cpu_s": round(T, 1),
           "stages": {k: [round(v, 2), round(100 * v / T, 1)] for k, v in tot.most_common()},
           "by_domain": {d: {k: round(v, 2) for k, v in c.most_common()} for d, c in per_dom.items()},
           "by_set": {s: {k: round(v, 2) for k, v in c.most_common()} for s, c in per_set.items()},
           "sub": {t: {k: round(v, 2) for k, v in c.most_common(8)} for t, c in sub_by_top.items()}}
    amdahl = {}
    for k, (v, pc) in out["stages"].items():
        amdahl[k] = round(1 / (1 - v / T), 2) if v < T else None              # speedup if the stage cost became 0
    out["amdahl_if_removed"] = amdahl
    json.dump(out, open("results/L3/ar6/costs.json", "w"), indent=1)
    return out


if __name__ == "__main__":
    o = main()
    print("tasks", o["tasks_profiled"], "total", o["total_cpu_s"])
    for k, v in o["stages"].items():
        print(f"  {k:24s} {v[0]:8.2f} s {v[1]:5.1f}%  removal->x{o['amdahl_if_removed'][k]}")
    for t, c in o["sub"].items():
        print(" ", t, c)
    for d, c in o["by_domain"].items():
        print(" ", d, {k: v for k, v in list(c.items())[:6]})
